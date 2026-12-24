# Copyright (C) 2026 ISURKI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# SPDX-License-Identifier: GPL-3.0-or-later

from machine import UART, Pin
from modules import utils
import time
import json
from modules.config_manager import config_manager
import os
import asyncio

try:
    _ = ConnectionError
except NameError:
    class ConnectionError(Exception):
        pass
try:
    _ = ConnectionAbortedError
except NameError:
    class ConnectionAbortedError(Exception):
        pass

# MQTT uses TLS only on this port and with communications.mqtt.sec_tag set in
# dynamic_config.json: the modem security tag under which the broker CA was
# stored with AT%CMNG (see docs-site/docs/security-provisioning.md).
MQTT_TLS_PORT = 8883

def _mask_credentials(command):
    # AT#XMQTTCON=1,"<user>","<passwd>","<url>",<port>[,<sec_tag>]: url/port/sec_tag are split from the right so commas inside user/passwd can't leak.
    if command.startswith("AT#XMQTTCON=1,"):
        head = command.split(",", 1)[0]
        tail = command.rsplit(",", 3)[-3:]
        if not tail[1].isdigit():  # No sec_tag: tail is <passwd>,<url>,<port>
            tail = tail[1:]
        return head + ',"***","***",' + ",".join(tail)
    # Position sent with the vandalism alarm, and output of the remote console.
    if command.startswith("AT#XMQTTPUB="):
        parts = command.split('"', 3)
        if len(parts) == 4 and ("/alarms/" in parts[1] or "/repl_out/" in parts[1]):
            msg_len = len(parts[3].rsplit('"', 1)[0])
            return f'AT#XMQTTPUB="{parts[1]}",<{msg_len} chars>'
    if command.startswith("AT%LOCATION=2,"):
        return "AT%LOCATION=2,***"
    return command

def _mask_response(response):
    """Hides the GPS position and stray pieces of a hex downlink in the modem's lines."""
    lines = []
    for line in response.split("\r\n"):
        if line.startswith("#XGPS:") and line.count(",") >= 2:
            line = "#XGPS: *** (position)"
        elif utils.is_long_hex(line):
            line = f"<{len(line)} chars>"
        lines.append(line)
    return "\r\n".join(lines)

class NBIoT:
    def __init__(self, uart_id, tx_pin, rx_pin, baudrate=9600, timeout=1000):
        """
        Initializes the NB-IoT module.

        Args:
            uart_id: The ID of the UART peripheral (e.g., 0, 1, 2).
            tx_pin: The GPIO pin number for UART TX.
            rx_pin: The GPIO pin number for UART RX.
            baudrate: The baud rate for UART communication (default: 9600).
            timeout: Timeout in milliseconds for reading responses (default: 1000).
        """
        self.tx_pin = tx_pin if tx_pin is not None else config_manager.static_config.get("pinout", {}).get("nb-iot", {}).get("tx_pin", 4)
        self.rx_pin = rx_pin if rx_pin is not None else config_manager.static_config.get("pinout", {}).get("nb-iot", {}).get("rx_pin", 2)
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(self.tx_pin), rx=Pin(self.rx_pin), rxbuf=8192, timeout=timeout)
        self.received_messages = []
        # Bytes read from the UART but not consumed yet. Kept across commands so a URC
        # arriving in the same read as a response isn't thrown away with it.
        self._rx = b""
        # (topic_length, message_length) of a #XMQTTMSG whose body hasn't fully arrived.
        self._pending_msg = None
        # Operators to avoid due to known protocol issues or poor performance
        self.BLACKLIST = {
            2: ['21403'],  # Block Orange NB-IoT 21403 (MQTT downlinks not working?)
            1:  ['21401']   # Block Vodafone LTE-M (Vodafone does not support eDRX over LTE-M)
        }
        # Preferred operators known for high stability and full feature support
        self.WHITELIST = {
            2: ['21407'], #Movistar
            1:  ['21407'] #Movistar
        }

    async def send_at_command(self, command, expected_response="OK", timeout=1000):
        """
        Sends an AT command to the NB-IoT module and waits for a response.

        Args:
            command: The AT command string to send.
            expected_response: The expected response string (default: "OK").
            timeout: Timeout in milliseconds for waiting for the response (default: 1000).

        Returns:
            The response string from the module, or None if a timeout occurs.
        """
        # Leftover lines from a previous command would be mistaken for this one's response;
        # URCs among them (MQTT downlinks) are queued, the rest is stale and dropped.
        self._service_rx(keep_lines=False)
        self.uart.write(command + "\r\n")
        utils.log_debug(f"Sent AT command: {_mask_credentials(command)}")

        response = await self._wait_for_response(expected_response, timeout)

        if response:
            utils.log_debug(f"Received response: {_mask_response(response)}")
        else:
            utils.log_error(f"Timeout waiting for response to AT command: {_mask_credentials(command)}")
        return response
    
    async def send_at_command_check(self, command, expected_response="OK", timeout=2000, retries=3, retry_delay=1000):
        """
        Sends an AT command and checks the response, retrying if necessary.

        Args:
            command: The AT command to send.
            expected_response: The expected response string.
            timeout: The timeout in milliseconds for each attempt.
            retries: The number of retry attempts.

        Returns:
            True if the command was successful, False otherwise.
        """
        for i in range(retries):
            response = await self.send_at_command(command, expected_response, timeout)
            if response and expected_response in response:
                return True
            utils.log_warning(f"AT command failed, retrying ({i+1}/{retries})...")
            
            await asyncio.sleep_ms(retry_delay)  # Wait before retrying
            
        utils.log_error(f"AT command '{_mask_credentials(command)}' failed after {retries} retries.")
        return False
    
    # Extra wait for a #XMQTTMSG body that has been announced but hasn't fully arrived yet.
    _MSG_GRACE_MS = 5000
    # Safety cap for self._rx if the modem sends something with no line endings.
    _RX_MAX = 16384

    def _read_uart(self):
        """Appends whatever the UART has right now to self._rx (non-blocking)."""
        n = self.uart.any()
        if n:
            try:
                data = self.uart.read(n)
                if data:
                    self._rx += data
            except Exception as e:
                utils.log_error(f"Error reading UART: {e}")
        if len(self._rx) > self._RX_MAX and self._pending_msg is None:
            utils.log_warning(f"Discarding {len(self._rx)} unparsed UART bytes.")
            self._rx = b""

    def _start_mqtt_msg(self, line):
        """Stores the lengths announced by '#XMQTTMSG: <topic_length>,<message_length>'.
        The body follows as <topic>\\r\\n<message>\\r\\n, possibly in later UART reads."""
        try:
            topic_len, msg_len = line.split(":", 1)[1].split(",")
            self._pending_msg = (int(topic_len), int(msg_len))
        except (ValueError, IndexError):
            utils.log_warning(f"#XMQTTMSG without lengths ({line}), reading topic and message as lines.")
            self._pending_msg = (-1, -1)

    def _take_mqtt_msg(self):
        """
        Takes the pending #XMQTTMSG body out of self._rx and queues it.
        Returns False while the body is still incomplete.
        """
        topic_len, msg_len = self._pending_msg
        rx = self._rx
        if topic_len >= 0:
            end = topic_len + 2 + msg_len
            if len(rx) < end:
                return False
            if rx[topic_len:topic_len + 2] != b"\r\n":
                utils.log_warning("#XMQTTMSG lengths don't match the body, reading topic and message as lines.")
                self._pending_msg = (-1, -1)
                return self._take_mqtt_msg()
            topic, message, self._rx = rx[:topic_len], rx[topic_len + 2:end], rx[end:]
        else:
            i = rx.find(b"\r\n")
            j = rx.find(b"\r\n", i + 2) if i >= 0 else -1
            if j < 0:
                return False
            topic, message, self._rx = rx[:i], rx[i + 2:j], rx[j + 2:]

        self._pending_msg = None
        topic = topic.decode("utf-8", "ignore")
        message = message.decode("utf-8", "ignore")
        utils.log_info(f"URC MQTT Message Received - Topic: {topic}, Message: {utils.mask_downlink(message)}")
        self.received_messages.append({'topic': topic, 'message': message})
        return True

    def _parse_mqtt_evt_urc(self, urc_line):
        """Parses a #XMQTTEVT URC."""
        # Expected format: #XMQTTEVT: <evt_type>,<result>
        try:
            parts = urc_line.split(':', 1)[1].strip().split(',')
            if len(parts) == 2:
                evt_type = int(parts[0])
                result = int(parts[1])
                utils.log_debug(f"URC MQTT Event Received - Type: {evt_type}, Result: {result}")
                if result != 0:
                    utils.log_error(f"MQTT Event indicates failure (Type: {evt_type}, Result: {result})")
            else:
                 utils.log_warning(f"Could not parse MQTT event URC: {urc_line}")
        except Exception as e:
            utils.log_error(f"Error parsing MQTT event URC: {e}, Line: {urc_line}")

    def _service_rx(self, keep_lines=True, expected_response=None, response_lines=None):
        """
        Reads the UART and consumes the complete lines in self._rx. MQTT URCs
        (#XMQTTMSG, #XMQTTEVT) are handled here and never reach a command's response;
        other lines go to response_lines, or are dropped if keep_lines is False.

        Returns the joined response as soon as it contains expected_response, else None.
        Anything after it stays in self._rx for the next call.
        """
        self._read_uart()
        while True:
            if self._pending_msg is not None and not self._take_mqtt_msg():
                return None  # Downlink body still arriving
            idx = self._rx.find(b"\r\n")
            if idx < 0:
                return None
            line = self._rx[:idx].decode("utf-8", "ignore").strip()
            self._rx = self._rx[idx + 2:]
            if not line:
                continue

            if line.startswith("#XMQTTMSG:"):
                utils.log_info("#XMQTTMSG detected!")
                self._start_mqtt_msg(line)
            elif line.startswith("#XMQTTEVT:") and not (expected_response and expected_response in line):
                # Unless the command is waiting for this very event (e.g. "#XMQTTEVT: 0,0" on connect)
                self._parse_mqtt_evt_urc(line)
            elif keep_lines:
                response_lines.append(line)
                full_response_text = "\r\n".join(response_lines)
                if expected_response in full_response_text:
                    return full_response_text
            else:
                utils.log_debug(f"Discarding stale UART line: {_mask_response(line)}")

    async def _wait_for_response(self, expected_response, timeout):
        """
        Waits for a specific response, processing URCs in the meantime.
        Args:
            expected_response: The expected response string.
            timeout: Timeout in milliseconds.

        Returns:
            The full response string if the expected response is found, otherwise None.
        """
        start_time = time.ticks_ms()
        response_lines = []  # Lines that are part of this command's response (URCs excluded)

        while True:
            response = self._service_rx(True, expected_response, response_lines)
            if response is not None:
                return response
            elapsed = time.ticks_diff(time.ticks_ms(), start_time)
            # Don't walk away halfway through a downlink: its body would be lost.
            if elapsed >= timeout and (self._pending_msg is None or elapsed >= timeout + self._MSG_GRACE_MS):
                break
            await asyncio.sleep_ms(20)

        if self._pending_msg is not None:
            utils.log_error(f"#XMQTTMSG body still incomplete after {self._MSG_GRACE_MS} ms extra, dropping it.")
            self._pending_msg = None
        if response_lines:
            received = "\r\n".join(response_lines)
            utils.log_warning(f"Timeout waiting for '{expected_response}'. Received: {_mask_response(received)}")
        return None

    async def poll_urcs(self, listen_ms=0):
        """
        Handles the URCs the modem has already sent (plus any arriving within
        listen_ms) without sending a command. Used to catch downlinks that
        arrive after process_nbiot_downlinks() and before the ESP goes to sleep.

        Returns:
            The number of MQTT messages waiting in the queue.
        """
        start_time = time.ticks_ms()
        while True:
            self._service_rx(keep_lines=False)
            elapsed = time.ticks_diff(time.ticks_ms(), start_time)
            if elapsed >= listen_ms and (self._pending_msg is None or elapsed >= listen_ms + self._MSG_GRACE_MS):
                break
            await asyncio.sleep_ms(20)
        if self._pending_msg is not None:
            utils.log_error("#XMQTTMSG body incomplete while polling URCs, dropping it.")
            self._pending_msg = None
        return len(self.received_messages)
    
    async def select_SIM(self, external_sim=True):
        """
        Selects between the eSIM of the NB-IoT module o the physical external sim.

        Args:
            sim: eSIM or external.

        Returns:
            True if successful.
        """
        
        if not await self.send_at_command_check("AT+CFUN=0"): # Modem must be disabled before changing the SIM
            return False
        
        if not await self.send_at_command_check("AT#XGPIOCFG=1,12"): # Set GPIO12 as output.
            return False
        
        if (external_sim):
            if not await self.send_at_command_check("AT#XGPIO=0,12,0"): # Set GPIO12 low.
                return False
            
        else:
            if not await self.send_at_command_check("AT#XGPIO=0,12,1"): # Set GPIO12 high.
                return False
            
        return True
            
    def _parse_cops_response(self, response):
        """
        Parses the response from AT+COPS=? to extract a list of (PLMN, AcT) tuples.
        Example input: '+COPS: (1,"","","21407",7),(1,"","","21403",9)\r\nOK\r\n'
        Example output: [('21407', '7'), ('21403', '9')]
        """
        networks = []
        if not response or "+COPS:" not in response:
            return networks
        
        try:
            # Remove the '+COPS: ' prefix to isolate the data
            response_part = response.split('+COPS: ')[1]
            
            # Split the string into individual network entries
            entries = response_part.split('),(')
            
            for entry in entries:
                parts = entry.split(',')
                
                # Basic validation to ensure the entry has enough components
                if len(parts) < 5:
                    continue

                # The PLMN is usually the 4th part (index 3)
                plmn = parts[3].strip().replace('"', '')
                
                # The AcT is the 5th part (index 4)
                # CRITICAL FIX: The last entry often contains trailing garbage (e.g., "9)\r\nOK").
                # We split by ')' and take the first part to safely isolate the number.
                act = parts[4].split(')')[0].strip()
                
                # Ensure PLMN is valid and AcT is purely numeric before appending
                if plmn and act.isdigit():
                    networks.append((plmn, act))
                    
        except Exception as e:
            # Catch parsing errors to prevent crashing the main application loop
            print(f"Error parsing COPS response: {e}")
            
        return networks
    
    def _parse_gps_response(self, response):
        """
        Parses the response from GPS to extract latitude, longitude, elevation and datetime.
        Example input: '#XGPS: 35.457576,139.625090,121.473785,22.199919,0.442868,0.000000,"2021-06-02 06:25:48"'
        Example output: [35.457576, 139.62509, 121.473785, "2021-06-02 06:25:48"]
        """
        gps_data = []
        if not response or "#XGPS:" not in response:
            return gps_data
        
        try:
            # Remove the '#XGPS: ' prefix and any leading/trailing whitespace
            response_part = response.strip().split('#XGPS:')[1].strip()
            
            # Split the CSV string into individual components
            parts = response_part.split(',')
            
            # Basic validation to ensure we have at least latitude, longitude and elevation
            if len(parts) >= 3:
                # Convert the specific indices to float for numerical processing
                latitude = float(parts[0].strip())
                longitude = float(parts[1].strip())
                elevation = float(parts[2].strip())
                gps_time = parts[6].strip()
                gps_time = gps_time.replace('"', '')
                
                gps_data = [latitude, longitude, elevation, gps_time]
                
        except Exception as e:
            # Catch parsing errors to prevent crashing the main application loop
            print(f"Error parsing GPS response: {type(e).__name__}")
            
        return gps_data
    
    async def get_gps_coords(self, ntn=False):
        """
        Connects to the NTN NB-IoT network.

        Returns:
            True if the connection is successful, False otherwise.
        """

        if not await self.send_at_command_check("AT+CFUN=4"):
            utils.log_error("Failed to set flight mode.")
            return False
        if not await self.send_at_command_check("AT%XANTCFG=1"):
            utils.log_error("Failed to set ANT conf.")
            return False
        if not await self.send_at_command_check("AT%XCOEX0=1,1,1570,1580"):
            utils.log_error("Failed to enable COEX pin for GPS.")
            return False
        if ntn:
            if not await self.send_at_command_check("AT%XSYSTEMMODE=0,0,1,0,0"):
                utils.log_error("Failed to set system mode.")
                return False
        else:
            if not await self.send_at_command_check("AT%XSYSTEMMODE=0,0,1,0"):
                utils.log_error("Failed to set system mode.")
                return False
        if not await self.send_at_command_check("AT+CFUN=31"):
            utils.log_error("Failed to enable GPS.")
            return False
        if not await self.send_at_command_check("AT#XGPS=1,0,0,0", expected_response = "XGPS"):
            utils.log_error("Failed to start GPS data adquisition.")
            return False
                
        gps_response = await self._wait_for_response("#XGPS", timeout=60000)
        utils.log_info(f"GPS response: {_mask_response(gps_response) if gps_response else None}")
        
        if not await self.send_at_command_check("AT#XGPS=0"):
            utils.log_error("Failed to shutdown GPS stack.")
            return False
        
        if not await self.send_at_command_check("AT+CFUN=30"):
            utils.log_error("Failed to turn off GPS.")
            return False
        
        if gps_response and "XGPS" in gps_response:
            return self._parse_gps_response(gps_response)
        
        return []
    
    async def connect_ntn(self, lat = None, lon = None, elevation = None, apn = None):

        """
        Connects to the NTN NB-IoT network.

        Returns:
            True if the connection is successful, False otherwise.
        """
        
        if lat == None or lon == None or elevation == None:
            utils.log_info("Can't connect to NTN network without exact position (lat/long/elevation missing). Trying to fix GPS...")
            gps_data = await self.get_gps_coords(ntn=True)
            if gps_data == []:
                return False
            lat = gps_data[0]
            lon = gps_data[1]
            elevation = gps_data[2]
            gps_time = gps_data[3]
            
            from modules.power_manager import pm
            pm.set_rtc_time(gps_time, mode = "GPS")
            
        if apn == None:
            utils.log_error("Can't connect to NTN network without APN.")
            return False
        
        else:

            if not await self.send_at_command_check("AT%XSYSTEMMODE=0,0,0,0,1"):
                utils.log_error("Failed to set system mode.")
                return False
            if not await self.send_at_command_check('AT%XBANDLOCK=2,,"23,255,256"'):
                utils.log_error("Failed to set band lock.")
                return False
            if not await self.send_at_command_check(f'AT%LOCATION=2,"{lat}","{lon}","{elevation}",10,0'):
                utils.log_error("Failed to set location.")
                return False
            if not await self.send_at_command_check(f'AT+CGDCONT=1,"IP","{apn}"'):
                utils.log_error("Failed to set APN.")
                return False
            if not await self.send_at_command_check("AT+CFUN=1"):
                utils.log_error("Failed to turn on the modem.")
                return False
            
            if await self.wait_for_network_connection(timeout=300000): # Wait for connection
                utils.log_info(f"Successfully connected to NTN network!")
                return True
                
        return False

    async def connect(self, connection_preference, edrx = True, apn = None, ntn = False):

        """
        Connects to the NB-IoT network.

        Returns:
            True if the connection is successful, False otherwise.
        """

        if connection_preference == 0:
            utils.log_warning("Automatic connection_preference (0) is not supported yet. Forcing NB-IoT (2) for this connection attempt.")
            connection_preference = 2

        if not await self.send_at_command_check("AT"):
            return False

        if not await self.send_at_command_check("AT#XSLMVER"):  
            return False
        
        if not await self.send_at_command_check("AT+CGMR"):  
            return False
        
        response = await self.send_at_command("AT%XMONITOR")
        
        if await self.wait_for_network_connection(timeout=1000):
            utils.log_info("Device already fully connected. Skipping selection.")            
        else:
            
            query_response = await self.send_at_command("AT%XSYSTEMMODE?", "%XSYSTEMMODE:") 
            current_mode_val = -1 
            if query_response:
                try:
                    current_mode_val = int(query_response.strip().split(',')[-1])
                except (IndexError, ValueError) as e:
                    utils.log_warning(f"Could not parse current system mode: {e}")

            if current_mode_val != connection_preference:
                utils.log_info(f"Setting system mode to {connection_preference}...")
                if not await self.send_at_command_check(f"AT%XSYSTEMMODE=1,1,0,{connection_preference}"):
                    utils.log_error("Failed to set system mode.")
                    return False
            else:
                utils.log_info(f"System mode already set correctly ({current_mode_val}). Skipping.")
                
            # --- Configure RAI --> Release Assistance Indication ---

            query_response = await self.send_at_command("AT%RAI?", "%RAI:") 
            current_mode_val = -1 
            if query_response:
                try:
                    current_mode_val = int(query_response.strip().split(": ")[-1])
                except (IndexError, ValueError) as e:
                    utils.log_warning(f"Could not parse RAI: {e}")

            if current_mode_val != 1:
                utils.log_info(f"Setting RAI to 1...")
                if not await self.send_at_command_check("AT%RAI=1"):
                    utils.log_error("Failed to set RAI.")
                    return False
            else:
                utils.log_info(f"RAI already set correctly ({current_mode_val}). Skipping.")
                
            # --- Request DNS servers with PCO instead of ePCO ---
            # With ePCO some networks give no DNS server on NB-IoT, and the MQTT broker hostname can't be resolved.
            # Set before attaching. Not fatal: a broker configured by IP address doesn't need DNS.

            if not await self.send_at_command_check("AT%XEPCO=0"):
                utils.log_warning("Failed to select PCO, the network may not provide DNS servers.")

            # --- Configure eDRX mode ---
            if edrx:

                if connection_preference == 1:
                    desired_mode_val = 4
                elif connection_preference == 2:
                    desired_mode_val = 5

                if not await self.send_at_command_check('AT%PERIODICSEARCHCONF=0,0,0,1,"0,10,40,,5","1,300,600,1800,1800,3600"'): 
                    return False
                             
                if not await self.send_at_command_check(f'AT+CEDRXS=1,{desired_mode_val},"0011"'): 
                    return False
                
                if not await self.send_at_command_check(f'AT%XPTW={desired_mode_val},"0000"'): 
                    return False

            if apn != None:
                if not await self.send_at_command_check(f'AT+CGDCONT=1,"IP","{apn}"', "OK", timeout=1000): 
                    return False
            if not await self.send_at_command_check("AT+CFUN=1", "OK", timeout=1000): 
                return False
            
            utils.log_info("Starting smart network selection...")
            is_connected = False

            scan_response = await self.send_at_command('AT+COPS=?', timeout=300000)
            
            if scan_response and "+COPS:" in scan_response:
                
                if connection_preference == 1:
                    desired_act= 7
                elif connection_preference == 2:
                    desired_act = 9
                
                available_nets = self._parse_cops_response(scan_response)
                blacklist = self.BLACKLIST.get(connection_preference, [])
                whitelist = self.WHITELIST.get(connection_preference, [])
                
                valid_nets = [n for n in available_nets if int(n[1]) == desired_act and n[0] not in blacklist]
                priority_group = [n for n in valid_nets if n[0] in whitelist]
                others_group = [n for n in valid_nets if n[0] not in whitelist]
                
                final_candidates = priority_group + others_group
                utils.log_info(f"Found {len(priority_group)} priority networks and {len(others_group)} regular networks.")

                # 2. Connect only to allowed networks
                for plmn, act in final_candidates:
                    is_priority = plmn in whitelist
                    utils.log_info(f"Attempting connection to PLMN: {plmn} (Priority: {is_priority})")
                    
                    # Pass the AcT too: with only the PLMN, the modem picks the RAT itself and can land on LTE-M.
                    if await self.send_at_command_check(f'AT+COPS=1,2,"{plmn}",{desired_act}', timeout = 10000):
                        # Async wait of 1 minute for each operator.
                        if await self.wait_for_network_connection(timeout=30000): 
                            utils.log_info(f"Successfully connected to {plmn}!")
                            is_connected = True
                            break
                    utils.log_warning(f"Failed to initiate connection to {plmn}.")
            
            # 3. Plan B: Automatic Fallback
            if not is_connected:
                utils.log_warning("Manual selection failed. Falling back to automatic mode.")
                await self.send_at_command_check('AT+COPS=0')
                is_connected = await self.wait_for_network_connection(timeout=60000)

            if not is_connected:
                utils.log_error("Failed to connect to any network.")
                return False
            
            if not await self.send_at_command_check('AT+CPSMS=0'): 
                return False            
        
            if not await self.send_at_command_check("AT+CPSMS?", "OK", timeout=1000): 
                return False

            if not await self.send_at_command_check("AT%XMONITOR", "OK", timeout=1000): 
                return False

        utils.log_info("Connected to NB-IoT network.")
        
        if edrx:
            if not await self.send_at_command("AT+CEDRXRDP", expected_response = "CEDRXRDP", timeout=4000):
                utils.log_error("Failed to set eDRX mode.")
            else:
                utils.log_info("eDRX mode set.")
            
        return True
    
    async def verify_data_connectivity(self):
        """
        Verifies if any PDP context has a valid IP address assigned using AT+CGDCONT?.
        This command directly returns the dynamic parameters of the data session.
        
        Returns:
            bool: True if a non-empty IP address is found in any context, False otherwise.
        """
        # AT+CGDCONT? returns the current definition of all contexts
        # Format: +CGDCONT: <cid>,"<PDP_type>","<APN>","<IP_address>",...
        
        res = await self.send_at_command("AT+CGDCONT?")
        
        if res and "+CGDCONT:" in res:
            try:
                lines = res.split('\r\n')
                for line in lines:
                    if line.startswith("+CGDCONT:"):
                        parts = line.split(',')
                        
                        # We need at least 4 parts to reach the IP address field (index 3)
                        if len(parts) >= 4:
                            # Clean the IP address from quotes and whitespace
                            ip_addr = parts[3].strip('"').strip()
                            
                            # Check if the IP is valid (not empty and not 0.0.0.0)
                            if ip_addr and ip_addr != "0.0.0.0":
                                # Extract CID for logging purposes
                                cid = parts[0].split(': ')[1]
                                utils.log_info(f"Verified data session on CID {cid}. IP: {ip_addr}")
                                return True
                                
                utils.log_warning("Contexts found, but no valid IP address assigned yet.")
            except Exception as e:
                utils.log_error(f"Error parsing CGDCONT response: {e}")

        utils.log_error("No active data context with IP connectivity found.")
        return False
    
    async def wake_up(self, max_attempts = 5):
        """
        Wake up NB-IoT module from sleep (AT#XSLEEP=2 or AT#XSLEEP=0)

        Returns:
            True if wake up is successful, False otherwise.
        """
        
        active = False
        attempts = 0
        
        while (not active) and (attempts < max_attempts):
        
            if not await self.send_at_command_check("AT", "OK", timeout=1000, retries = 1):
                Pin(config_manager.static_config.get("pinout", {}).get("nb-iot", {}).get("nb_iot_wake_up", 18), Pin.OUT, value=0, hold=True)
                
                await asyncio.sleep_ms(100)
                
                Pin(config_manager.static_config.get("pinout", {}).get("nb-iot", {}).get("nb_iot_wake_up", 18), Pin.OUT, value=1, hold=True)
                attempts += 1
            
            else:
                utils.log_info("NB-IoT module woken up.")
                return True

        utils.log_info("Could not wake up NB-IoT module.")
        return False
    
    async def sleep(self):
        """
        Enter Sleep. In this mode, both the SLM service and the LTE connection are maintained.

        Returns:
            True if enter sleep state was successful, False otherwise.
        """

        if not await self.send_at_command_check("AT#XSLEEP=2", "OK", timeout=1000): # SLM service and the LTE connection are maintained.
            return False

        utils.log_info("NB-IoT module to sleep, SLM service and the LTE connection are maintained.")
        return True
    
    async def disconnect(self):
        """
        Enter Idle. In this mode, both the SLM service and the LTE connection are terminated.

        Returns:
            True if disconnection was successful, False otherwise.
        """

        if not await self.send_at_command_check("AT+CFUN=4", "OK", timeout=1000): # Set flight mode.
            return False

        if not await self.send_at_command_check("AT#XSLEEP=0", "OK", timeout=1000): # SLM service and the LTE connection are terminated.
            return False

        utils.log_info("Disconnected from NB-IoT network.")
        return True
    
    async def reset(self):
        """
        Performs a soft reset of the nRF91 Series SiP

        Returns:
            True if reset was successful, False otherwise.
        """

        return await self.send_at_command_check("AT#XRESET", "Ready", timeout=4000)
    
    async def hard_reset(self):
        """
        Performs a hard reset of the nRF91 Series SiP

        Returns:
            True if reset was successful, False otherwise.
        """
        
        EN_COM_MODULE = config_manager.static_config.get("pinout", {}).get("control", {}).get("en_nbiot_pin", 5)
        
        Pin(EN_COM_MODULE, Pin.OUT, Pin.PULL_UP, value=0, hold=True)
        
        await asyncio.sleep_ms(5000)
        
        Pin(EN_COM_MODULE, Pin.OUT, Pin.PULL_UP, value=1, hold=True)
        
        await asyncio.sleep_ms(1000)

        return await self.send_at_command_check("AT", timeout=4000)

    async def check_network_connection(self):
        """
        Checks if module is connected to the network.

        Returns:
            True if connected, False otherwise.
        """
        response = await self.send_at_command("AT%XMONITOR")
        if response and ("%XMONITOR: 1" in response or "%XMONITOR: 5" in response):
            utils.log_info("NB-IoT module connected to the network.")
            
            if await self.verify_data_connectivity():
                utils.log_info("Device fully connected with IP address.")
                return True
            else:
                utils.log_warning("Attached to network but no IP yet.")
                
        return False
    
    async def get_signal_data(self):
        """
        Retrieves signal quality data from modem.

        Returns:
            RSRP,RSQR
        """
        response = await self.send_at_command("AT+CESQ", "+CESQ:", timeout=2000) 
        if response:
            try:
                # Look for the +CESQ line itself rather than assuming it's the first one.
                line = next(l for l in response.split("\r\n") if l.startswith("+CESQ:"))
                data = line.split(":", 1)[1].strip().split(",")
                rsrq = int(data[4])
                rsrp = int(data[5])
                utils.log_info(f"Modem RSRP: {rsrq} Modem RSQR: {rsrp}")
                return [rsrq, rsrp]
            except (IndexError, ValueError, StopIteration) as e:
                utils.log_error(f"Error parsing modem signal data: {e}, response: {response}")
                return None
        else:
            utils.log_error("Failed to get modem signal data.")
            return None

    async def wait_for_network_connection(self, timeout=60000):
        """
        Waits for the device to connect to the network.

        Args:
            timeout: Timeout in milliseconds.

        Returns:
            True if the connection is successful, False otherwise.
        """
        start_time = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start_time) < timeout:
            response = await self.send_at_command("AT%XMONITOR")
            if response and ("%XMONITOR: 1" in response or "%XMONITOR: 5" in response):
                
                if await self.verify_data_connectivity():
                    utils.log_info("Device fully connected with IP address.")
                    return True
                else:
                    utils.log_warning("Attached to network but no IP yet. Retrying...")
                    
            await asyncio.sleep_ms(2000)
            
        return False
    
    async def get_ip_address(self):
        """
        Gets the IP address assigned to the module.

        Returns:
            The IP address as a string, or None if an error occurred.
        """
        response = await self.send_at_command("AT+CGPADDR=1")
        if response and "+CGPADDR: 1," in response:
            parts = response.split(",")
            if len(parts) == 2:
                ip_address = parts[1].replace('"', "")
                return ip_address
        return None
    
    async def get_network_time(self):
        """Gets the current time from the modem's RTC (using AT+CCLK?).

        Returns:
            The time as a string in the format "yy/MM/dd,hh:mm:ss+TZ",
            or None if an error occurred.  This is the format returned by the modem.
        """
        response = await self.send_at_command("AT+CCLK?", "+CCLK:", timeout=2000) 
        if response:
            try:
                time_str = response.split('"')[1]  
                utils.log_info(f"Modem time: {time_str}")
                return time_str
            except (IndexError, ValueError) as e:
                utils.log_error(f"Error parsing modem time response: {e}, response: {response}")
                return None
        else:
            utils.log_error("Failed to get time from modem.")
            return None
    
    async def mqtt_configure(self, client_id, keep_alive, clean_session):

        """
        Configure the MQTT client before connecting to a broker.

        Args:
            client_id: Indicates the MQTT Client ID.
            keep_alive: Indicates the maximum Keep Alive time in seconds for MQTT.
            clean_session: 0 to connect to a MQTT broker using a persistent session. 1 to connect to a MQTT broker using a clean session.

        Returns:
            True if the configuration was successful, False otherwise.

        """

        if not await self.send_at_command_check(f'AT#XMQTTCFG="{client_id}",{keep_alive},{clean_session}', timeout = 2000):
            utils.log_error("Failed to configure MQTT connection.")
            return False
        
        utils.log_info("MQTT connection successfully configured.")
        return True
    
    async def mqtt_connect(self, username, password, url, port, sec_tag=None):

        """
        Connect to the MQTT broker, over TLS if a sec_tag is configured and the
        port is MQTT_TLS_PORT, or without encryption otherwise (devices deployed
        before 2.0.8, with no CA in the modem).

        The Serial LTE Modem enables TLS (with TLS_PEER_VERIFY_REQUIRED and the
        broker hostname checked against its certificate) when it's given a sec_tag.
        A failed TLS connection is never retried without TLS.

        Args:
            username: Indicates the MQTT client username.
            password: Indicates the MQTT client password in cleartext.
            url: Indicates the MQTT broker hostname (with TLS, it must match the broker certificate).
            port: Indicates the MQTT broker port.
            sec_tag: Modem security tag holding the broker CA certificate (provisioned
                with AT%CMNG), or None if there isn't one.

        Returns:
            True if the connection was successful, False otherwise.

        """

        command = f'AT#XMQTTCON=1,"{username}","{password}","{url}",{port}'
        if sec_tag is not None and int(port) == MQTT_TLS_PORT:
            command += f",{int(sec_tag)}"
        else:
            utils.log_warning(f"MQTT without TLS (port {port}, sec_tag {sec_tag}): TLS needs port {MQTT_TLS_PORT} and a sec_tag.")

        if not await self.send_at_command_check(command, expected_response = "#XMQTTEVT: 0,0", retries=2, timeout = 30000):
            utils.log_error("Failed to configure MQTT connection.")
            return False
        
        utils.log_info("MQTT connection successfully configured.")
        return True
    
    async def mqtt_check_connection(self):

        """
        Checks if the MQTT client is still connected to the broker.

        Returns:
            True if connected, False otherwise.

        """

        res = await self.send_at_command("AT#XMQTTCON?", timeout = 1000)
        if res.strip("\r\nOK") == '#XMQTTCON: 0':
            utils.log_info("MQTT connection is closed.")
            return False
        else:
            utils.log_info("MQTT connection is alive.")
            return True
        
    async def mqtt_publish(self, topic, msg):

        """
        Publish MQTT message.

        Args:
            topic: Indicates the topic on which data is published.
            msg: Contains the payload on the topic being published.
        Returns:
            True if message is published, False otherwise.

        """

        if not await self.send_at_command_check(f'AT#XMQTTPUB="{topic}","{msg}",0,0', timeout = 2000):
            utils.log_error("Failed to configure MQTT connection.")
            return False
        
        utils.log_info(f"MQTT message successfully published to: {topic}")
        return True
    
    async def mqtt_subscribe(self, topic, QoS = 1):

        """
        Susbscribe MQTT message.

        Args:
            topic: Indicates the topic to subscribe to.
        Returns:
            True if successfully susbcribed, False otherwise.

        """

        if not await self.send_at_command_check(f'AT#XMQTTSUB="{topic}",{QoS}', timeout = 10000, retries = 5, retry_delay = 10000):
            utils.log_error("Failed to configure MQTT connection.")
            return False
        
        utils.log_info(f'Successfully subscribe to: {topic}')
        return True
    
    def get_mqtt_messages(self):
        """
        Retrieves and clears the list of received MQTT messages.

        Returns:
            A list of dictionaries, each containing 'topic' and 'message'.
            Returns an empty list if no messages have been received.
        """
        messages = self.received_messages 
        self.received_messages = [] # Clear the list after retrieving it
        return messages
    
    async def send_udp_data(self, server, port, serial_num, payload):
        """
        Sends data over UDP.

        Returns:
            True if success, false otherwise.
        """
        if not await self.send_at_command_check("AT#XSOCKET=1,2,0"):
            utils.log_error("Failed to open UDP socket.")
            return False
        full_payload = f'{serial_num}:{payload}'
        if not await self.send_at_command_check(f'AT#XSENDTO="{server}",{port},"{full_payload}"', expected_response = "OK", timeout = 10000):
            utils.log_error("Failed to send UDP data.")
            return False
        if not await self.send_at_command_check("AT#XSOCKET=0"):
            utils.log_error("Failed to close UDP socket.")
            return False
        return True

    def _read_full_response(self, timeout=10000, inactivity_timeout=10000):
        """
        - Uses the 2 URCs logic to detect the end.
        - ONLY sleeps if there is no data, to avoid overflow.
        - Has an inactivity timeout.
        - Returns BYTES.
        """
        response_bytes = bytearray()
        start_time = time.ticks_ms()
        last_data_time = time.ticks_ms() # Inactivity timer
        urc_pattern = b'#XHTTPCRSP:'
        urc_count = 0

        utils.log_debug(f"READ_USER_OPT: Starting read (timeout={timeout}ms, inactivity={inactivity_timeout}ms)...")

        while time.ticks_diff(time.ticks_ms(), start_time) < timeout:
            bytes_available = self.uart.any()
            if bytes_available:
                # <<< CHANGE: Read in larger blocks >>>
                read_size = min(bytes_available, 512) # Read up to 512 bytes
                new_data = self.uart.read(read_size)
                # <<< END CHANGE >>>
                if new_data:
                    # utils.log_debug(f"RAW READ USER OPT: Read {len(new_data)} bytes") # Very verbose
                    response_bytes.extend(new_data)
                    last_data_time = time.ticks_ms() # Reset timer

                    # Your 2 URCs logic (can give false positives with binary)
                    # Full recount for safety with large blocks
                    urc_count = response_bytes.count(urc_pattern)

                    if urc_count >= 2:
                        time.sleep_ms(50) # Short final wait
                        if self.uart.any(): response_bytes.extend(self.uart.read(self.uart.any()))
                        utils.log_info(f"READ_USER_OPT: Second {urc_pattern!r} detected ({len(response_bytes)} bytes).")
                        return bytes(response_bytes) # Success
            else:
                # CRITICAL! Only sleep if there is NO data.
                time.sleep_ms(1) # Yield CPU very briefly

            # Failsafe: Inactivity timeout
            if time.ticks_diff(time.ticks_ms(), last_data_time) > inactivity_timeout:
                utils.log_error(f"READ_USER_OPT: Inactivity timeout ({inactivity_timeout}ms). Returning {len(response_bytes)} bytes (URCs={urc_count}).")
                break # Exit while loop

        # General or inactivity timeout
        utils.log_error(f"READ_USER_OPT: Final timeout ({timeout}ms). Returning {len(response_bytes)} bytes (URCs={urc_count}).")
        return bytes(response_bytes) if response_bytes else None


    def _extract_body_binary(self, response_bytes):
        """
        adapted for BYTES.
        """
        if not response_bytes:
            utils.log_debug("Extract USER: No response bytes.")
            return None
        try:
            # BEWARE! split(b'\n') can be problematic with binary.
            lines = response_bytes.split(b'\n')
            capturing = False
            block = []
            urc_pattern = b'#XHTTPCRSP:'

            utils.log_debug(f"Extract USER: Processing {len(lines)} lines...")

            for i, line in enumerate(lines):
                clean_line = line.rstrip(b'\r') # Remove \r for startswith
                is_urc_line = clean_line.startswith(urc_pattern)

                if is_urc_line and not capturing:
                    capturing = True
                    utils.log_debug(f"Extract USER: Start capture found at line {i}.")
                    content = clean_line.split(None, 1)
                    if len(content) > 1:
                        utils.log_debug(f"Extract USER: Capturing trailing data on start line: {content[1][:20]!r}...")
                        block.append(content[1])
                    # Don't continue

                elif is_urc_line and capturing:
                    utils.log_debug(f"Extract USER: End capture found at line {i}.")
                    break # Exit for loop

                elif capturing:
                    block.append(line) # Add original line

            # Join captured lines
            joined_block = b'\n'.join(block)
            cleaned_body = joined_block.rstrip(b'\r\n') # Original final cleanup

            utils.log_info(f"Extract USER: Extracted {len(cleaned_body)} final bytes.")
            return cleaned_body if cleaned_body else None

        except Exception as e:
            utils.log_error(f"Critical error extracting HTTP body USER: {e!r}")
            return None

    # --- NEW Helper Function to Clear Buffer ---
    def _clear_uart_buffer(self, wait_ms=100):
        """Reads and discards any pending data in the UART buffer."""
        bytes_cleared = len(self._rx)
        self._rx = b""
        self._pending_msg = None
        read_start_time = time.ticks_ms()
        while self.uart.any() and time.ticks_diff(time.ticks_ms(), read_start_time) < 500: # Safety timeout
            data = self.uart.read(self.uart.any())
            if data:
                bytes_cleared += len(data)
            time.sleep_ms(5)
        if bytes_cleared > 0:
            utils.log_warning(f"CLEAR_UART: Discarded {bytes_cleared} unexpected bytes from UART buffer.")


    # --- Main Function (YOUR Original + 8KB Chunk + No Pause on Success + RECONNECT ON RETRY) ---
    # <<< chunk_size default to 8192 >>>
    async def download_file(self, ip_address, port, filename, local_filename, wdt = None, chunk_size=8192):
        """
        - WITHOUT connection check before each successful GET.
        - Retry: Long Pause + Close/Reopen Connection + Clear Buffer.
        - Optimized Read (_read_full_response with blocks > 1 byte).
        - Default chunk size increased to 8KB.
        - Removed 1s pause between successful chunks.
        """
        # <<< Modified name in log >>>
        utils.log_info(f"--- Starting Download USER BASE v17 (Chunk={chunk_size}B, Reconnect on Retry) ---")
        self._clear_uart_buffer() # Initial cleanup

        total_size = None
        bytes_downloaded = 0
        start_time_total = time.ticks_ms()
        connection_open = False
        download_successful = False

        try:
            os.remove(local_filename)
            utils.log_info(f"Previous local file '{local_filename}' deleted.")
        except OSError:
            pass

        file_mode = "wb"

        try:
            # STAGE 1: Open connection, request first chunk and get size
            utils.log_info(f"STEP 1: Connecting and requesting first chunk...")
            connect_command = f'AT#XHTTPCCON=1,"{ip_address}",{port}'
            if not await self.send_at_command_check(connect_command, "OK", timeout=20000, retries=1):
                utils.log_error("HTTP USER: Failed to open initial connection.")
                return False
            utils.log_info("HTTP USER: Connection open.")
            connection_open = True

            try:
                # Request first chunk using chunk_size
                range_header = f"Range: bytes=0-{chunk_size-1}\\r\\n"
                command = f'AT#XHTTPCREQ="GET","/{filename}","{range_header}"'
                utils.log_info(f"Sending command: {command}")
                self._clear_uart_buffer() # Clear just before sending GET
                self.uart.write(command + '\r\n')

                response_bytes = self._read_full_response(timeout=30000) # Read timeout a bit larger for large chunk
                if not response_bytes:
                    utils.log_error("HTTP USER: No response received for the first chunk.")
                    raise ConnectionError("No response for first chunk")

                # Parse size (no changes)
                total_size = None
                response_str_headers = response_bytes.decode('ascii', 'ignore')
                for line in response_str_headers.split('\r\n'):
                    if line.lower().startswith("content-range:"):
                        try:
                            size_str = line.split('/')[-1]
                            total_size = int(size_str)
                            utils.log_info(f"SUCCESS USER: Total file size discovered: {total_size} bytes.")
                            break
                        except Exception as e: utils.log_error(f"Failed to parse Content-Range USER: {e!r}")
                if total_size is None:
                    for line in response_str_headers.split('\r\n'):
                        if line.lower().startswith("content-length:"):
                            try:
                                total_size = int(line.split(':')[1].strip())
                                utils.log_warning(f"HTTP USER: Using Content-Length: {total_size} bytes.")
                                break
                            except Exception as e: utils.log_error(f"Failed to parse Content-Length USER: {e!r}")
                if total_size is None:
                    utils.log_error("Could not determine total file size USER. Aborting.")
                    utils.log_debug(f"Response received was:\n{response_str_headers[:500]}")
                    raise ValueError("Cannot determine file size USER")


                # Extract and write BODY
                utils.log_info("Extracting binary body from chunk #1 (USER)...")
                file_data = self._extract_body_binary(response_bytes)

                if file_data:
                    with open(local_filename, file_mode) as f: f.write(file_data)
                    bytes_written = len(file_data)
                    percentage = int((bytes_written / total_size) * 100) if total_size else 0
                    utils.log_info(f"Chunk #1 written (USER): {bytes_written} bytes. Total: {bytes_written}/{total_size} ({percentage}%)")
                    bytes_downloaded += bytes_written
                    file_mode = "ab"
                else:
                    utils.log_warning("HTTP USER: First chunk empty after extraction.")
                    bytes_downloaded = 0

            except Exception as e:
                utils.log_error(f"HTTP USER: Error processing first chunk: {e!r}")
                raise

            # ----------------------------------------------------------------------
            # STAGE 2: Loop for remaining chunks (NO pre-check, Modified Retry)
            # ----------------------------------------------------------------------
            utils.log_info(f"\nSTEP 2: Looping for remaining chunks (USER)...")
            retries_left_chunk = 3

            while bytes_downloaded < total_size:

                if total_size is not None and bytes_downloaded >= total_size - 1:
                     utils.log_info(f"Download complete (bytes descargados >= total_size - 1). Bytes: {bytes_downloaded}/{total_size}")
                     download_successful = True 
                     break
                    
                chunk_start = bytes_downloaded
                chunk_end = min(chunk_start + chunk_size - 1, total_size - 1)
                if chunk_start >= total_size: break

                print("\n" + "="*60)
                utils.log_info(f"Requesting Chunk (USER): bytes {chunk_start}-{chunk_end}")
                print("="*60)

                try:
                    # <<< ADDED: Verify/Reconnect BEFORE requesting >>>
                    # It's safer to do it here in case the server closed the connection
                    # after the previous chunk (even if we requested keep-alive)
                    conn_status_resp = await self.send_at_command('AT#XHTTPCCON?', '#XHTTPCCON:', timeout=5000)
                    if not (conn_status_resp and '#XHTTPCCON: 1,' in conn_status_resp):
                        utils.log_warning("HTTP USER: Connection lost before request. Reconnecting...")
                        # self.send_at_command_check("AT#XHTTPCCON=0", "OK", timeout=5000) # Unnecessary if already closed
                        if not await self.send_at_command_check(connect_command, "OK", timeout=20000, retries=1):
                            raise ConnectionError("Failed to reconnect USER") # Use standard
                        utils.log_info("HTTP USER: Reconnected.")
                        connection_open = True # Ensure flag
                    # <<< END VERIFY/RECONNECT >>>


                    # Request chunk
                    range_header = f"Range: bytes={chunk_start}-{chunk_end}\\r\\n"
                    command = f'AT#XHTTPCREQ="GET","/{filename}","{range_header}"'
                    utils.log_info(f"Sending command: {command}")
                    self._clear_uart_buffer() # Clear just before sending GET
                    self.uart.write(command + '\r\n')

                    # Read response (Timeout increased for large chunk)
                    response_bytes = self._read_full_response(timeout=30000) # Use optimized read
                    if not response_bytes:
                        utils.log_error("No response received for this chunk.")
                        raise ConnectionError("No response for chunk")

                    # Extract and write
                    file_data = self._extract_body_binary(response_bytes)

                    if file_data:
                        bytes_written = len(file_data)
                        expected_bytes_in_chunk = chunk_end - chunk_start + 1
                        is_last_chunk = (total_size is not None and chunk_end == total_size - 1)
                        
                        # <<< SIZE VALIDATION >>>
                        if not is_last_chunk and bytes_written < expected_bytes_in_chunk - 2:
                            utils.log_error(f"Error USER: Chunk {chunk_start}-{chunk_end} incorrect size. Expected: {expected_bytes_in_chunk}, Received: {bytes_written}.")
                            #raise ValueError("Incorrect chunk size received")
                            time.sleep(10)
                            self._clear_uart_buffer()
                        
                        else:
                    
                            with open(local_filename, file_mode) as f: f.write(file_data)
                            bytes_downloaded += bytes_written
                            percentage = int((bytes_downloaded / total_size) * 100) if total_size else 0
                            utils.log_info(f"Chunk written (USER): {bytes_written} bytes. Total: {bytes_downloaded}/{total_size} ({percentage}%)")
                            if file_mode == "wb": file_mode = "ab"
                            retries_left_chunk = 3 # Reset
                    else:
                        utils.log_error(f"Error USER: Chunk {chunk_start}-{chunk_end} received but no data (body).")
                        raise ValueError("Chunk extraction failed USER")

                # <<< EXCEPT BLOCK WITH MODIFIED RETRY (Close/Reopen) >>>
                except Exception as e:
                    utils.log_error(f"HTTP USER: Error processing chunk {chunk_start}-{chunk_end}: {e!r}")
                    if retries_left_chunk > 0:
                        retries_left_chunk -= 1
                        utils.log_warning(f"Retrying chunk ({retries_left_chunk} remaining)...")

                        # <<< NEW RETRY LOGIC (FORCE CLOSE/REOPEN) >>>
                        utils.log_info("Closing HTTP connection before retrying...")
                        # Use simple send_at_command, don't check response here
                        await self.send_at_command("AT#XHTTPCCON=0", "OK", timeout=5000)
                        connection_open = False # Mark as closed
                        utils.log_info("Waiting 10 seconds before retrying...")
                        time.sleep(10)
                        # DO NOT clear buffer here, the reconnect at the start of the loop will do it
                        # <<< END NEW LOGIC >>>

                        continue # Go back to the start of the while to retry this chunk
                    else:
                        utils.log_error("HTTP USER: Max retries reached. Aborting.")
                        raise ConnectionError("Chunk failed after retries USER") # Use standard
                # <<< END EXCEPT BLOCK >>>

                # <<< REMOVED PAUSE BETWEEN SUCCESSFUL CHUNKS >>>
                # time.sleep(1)
                
                #Feed WDT so it doesn't trigger during big downloads.
                if wdt != None:
                    wdt.feed()

            # Download nominally finished
            utils.log_info(f"--- Download USER Nominally Finished ({bytes_downloaded} bytes) ---")
            download_successful = True


        except Exception as e:
            utils.log_error(f"HTTP USER: FATAL error during download: {e!r}")
            download_successful = False
        finally:
            # Close connection at the end
            if connection_open:
                # Check status before closing
                conn_status_resp = await self.send_at_command('AT#XHTTPCCON?', '#XHTTPCCON:', timeout=5000)
                if conn_status_resp and '#XHTTPCCON: 1,' in conn_status_resp:
                    utils.log_info("HTTP USER: Closing connection (finally)...")
                    await self.send_at_command_check("AT#XHTTPCCON=0", "OK", timeout=10000)
                else:
                    # If it was already closed (e.g., by an error not caught before finally), do nothing
                    utils.log_info("HTTP USER: Connection was already closed in finally.")


        # Final size verification
        if download_successful: # Be more tolerant if total_size failed
            # Check size only if we got it
            if total_size is not None:
                try:
                    final_size = os.stat(local_filename)[6]
                    if abs(final_size - total_size) <= 1: #1 byte diff is ok :)
                        utils.log_info(f"--- Download USER Finished Successfully ({bytes_downloaded} bytes). Size verified. ---")
                        return True
                    else:
                        utils.log_error(f"--- Download USER Failed. FINAL SIZE INCORRECT. Expected: {total_size}, Got: {final_size} ---")
                        try: os.remove(local_filename)
                        except OSError: pass
                        return False
                except Exception as e_stat:
                    utils.log_error(f"--- Download USER Failed. Error verifying final size: {e_stat!r} ---")
                    try: os.remove(local_filename)
                    except OSError: pass
                    return False
            else: # If we couldn't get total_size but download_successful is True
                utils.log_warning(f"--- Download USER Finished ({bytes_downloaded} bytes), BUT total size unknown. Considered SUCCESS. ---")
                return True

        else: # If download_successful is False
            utils.log_error(f"--- Download USER Failed. Expected: {total_size}, Downloaded: {bytes_downloaded} ---")
            try:
                stat_info = os.stat(local_filename)
                if stat_info[6] > 0:
                    #os.remove(local_filename)
                    utils.log_warning(f"Incomplete/corrupt USER file '{local_filename}' deleted.")
            except OSError:
                pass
            return False
