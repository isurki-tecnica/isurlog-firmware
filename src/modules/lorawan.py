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
import asyncio
from modules.config_manager import config_manager

def _mask_at(text):
    """
    Hides the AppKey and the downlink data in the commands sent to the RAK3172
    and in its responses. A hex downlink may be a configuration with credentials.
    """
    lines = []
    for line in text.split("\r\n"):
        if line.startswith("AT+APPKEY="):
            line = "AT+APPKEY=***"
        elif line.startswith("+EVT:RX"):
            head, _, data = line.rpartition(":")
            line = f"{head}:<{len(data)} chars>"
        elif "DATA:" in line:
            head, data = line.split("DATA:", 1)
            line = f"{head}DATA:<{len(data)} chars>"
        elif utils.is_long_hex(line, 32):
            line = f"<{len(line)} chars>"
        lines.append(line)
    return "\r\n".join(lines)

class LoRaWAN:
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
        self.lorawan_class = config_manager.dynamic_config.get("communications", {}).get("lorawan", {}).get("class", 0)
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(self.tx_pin), rx=Pin(self.rx_pin), timeout=timeout)
        self.confirmed = False #ACK enabled or disabled.
        self.downlinks_queue = []

    async def send_at_command(self, command, expected_response="OK", timeout=1000, wait_full_timeout = False):
        """
        Sends an AT command to the NB-IoT module and waits for a response.

        Args:
            command: The AT command string to send.
            expected_response: The expected response string (default: "OK").
            timeout: Timeout in milliseconds for waiting for the response (default: 1000).

        Returns:
            The response string from the module, or None if a timeout occurs.
        """
        self.uart.write(command + "\r\n")
        utils.log_debug(f"Sent AT command: {_mask_at(command)}")

        response = await self._wait_for_response(expected_response, timeout, wait_full_timeout = wait_full_timeout)

        if response:
            utils.log_debug(f"Received response: {_mask_at(response)}")
        else:
            utils.log_error(f"Timeout waiting for response to AT command: {_mask_at(command)}")
        return response
    
    async def send_at_command_check(self, command, expected_response="OK", timeout=2000, retries=3):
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
            await asyncio.sleep_ms(1000)  # Wait before retrying
        utils.log_error(f"AT command '{_mask_at(command)}' failed after {retries} retries.")
        return False
    
    def _parse_rx_evt_urc(self, line):
        """
        Processes unsolicited notification codes (URCs) from the RAK3172.
        Extracts downlink data and stores it in the internal queue.
        """
        
        if "+EVT:RX" in line:
            # Class C: the RAK3172 also keeps every downlink in its buffer and hands it
            # over, in arrival order, through ATC+GETDL. Queuing the URC as well would
            # process each downlink twice (and out of order), so GETDL is the only source.
            if self.lorawan_class == 2:
                utils.log_debug(f"Class C downlink URC (will be fetched with ATC+GETDL): {line}")
                return
            try:
                # Expected format: +EVT:RX_1:-35:14:UNICAST:10:00d31f40
                parts = line.split(':')
                if len(parts) >= 6:
                    port = parts[5]
                    payload = parts[6].strip()
                    #utils.log_info(f"URC Downlink detected - Port: {port}, Data: {payload}")
                    self.downlinks_queue.append({'port': port, 'data': payload.upper()})
                else:
                    utils.log_debug(f"URC RX Event without payload or incomplete: {_mask_at(line)}")
            except Exception as e:
                utils.log_error(f"Error parsing RX URC: {e}")

    async def _wait_for_response(self, expected_response, timeout, wait_full_timeout = False, command=None): # Added command parameter
        """
        Waits for a specific response, processing URCs in the meantime.
        Args:
            expected_response: The expected response string.
            timeout: Timeout in milliseconds.

        Returns:
            The full response string if the expected response is found, otherwise None.
            
        """
        start_time = time.ticks_ms()
        buffer = ""
        response_lines = [] # Stores lines that ARE part of the expected response

        while time.ticks_diff(time.ticks_ms(), start_time) < timeout:
            if self.uart.any():
                try:
                    # Read everything available to avoid losing fast URCs
                    chunk = self.uart.read().decode('utf-8', 'ignore') # Ignore decoding errors
                    buffer += chunk
                except Exception as e:
                     utils.log_error(f"Error reading UART: {e}")
                     buffer = "" # Clear buffer in case of serious error
                
            # Process the buffer line by line
            while '\r\n' in buffer:
                line, buffer = buffer.split('\r\n', 1)
                line = line.strip() # Remove extra spaces

                if not line: # Ignore empty lines
                    continue

                # Check URCs FIRST
                if line.startswith("+EVT:RX"):
                    self._parse_rx_evt_urc(line)
                    continue  # A downlink URC is never part of the command's response

                # If it's not a known URC, add it to the response lines
                response_lines.append(line)
                # Check if the expected response is in the LAST line or in the set
                full_response_text = "\r\n".join(response_lines)
                if expected_response in full_response_text and not wait_full_timeout: 
                     return full_response_text

            await asyncio.sleep_ms(20)

        # Timeout: Return what was accumulated if it contains the response, otherwise None
        full_response_text = "\r\n".join(response_lines)
        if expected_response in full_response_text:
            print(_mask_at(full_response_text))
            return full_response_text
        else:
            # Log what was received if it's not the expected response
            if response_lines:
                 utils.log_warning(f"Timeout waiting for '{expected_response}'. Received: {_mask_at(full_response_text)}")
            return None

    async def set_network_mode(self, mode=1):
        """Sets the network working mode after checking the current mode.

        Args:
            mode: 0 = P2P_LORA, 1 = LoRaWAN (default), 2 = P2P_FSK.
                  (The actual meaning of these modes depends on your LoRaWAN module)

        Returns: True on success or if already set, False on failure.
        """

        query_response = await self.send_at_command("AT+NWM=?", "AT+NWM=") # Expect response starting with AT+NWM=
        current_mode = -1 # Indicate unknown state
        if query_response:
            try:
                # Expected response structure from query: AT+NWM=<mode>\r\nOK\r\n (or similar)
                mode_str = query_response.split("=")[1].strip("\r\nOK")
                current_mode = int(mode_str)
                utils.log_info(f"Current network mode from modem: {current_mode}")
            except (IndexError, ValueError) as e:
                utils.log_warning(f"Could not parse current network mode from '{query_response}': {e}")
        else:
            utils.log_warning("No response received for AT+NWM=? query.")

        if current_mode == mode:
            utils.log_info(f"Network mode already set to {mode}. Skipping.")
            return True
        else:
            utils.log_info(f"Setting network mode to {mode} (current: {current_mode})...")
            return await self.send_at_command_check(f"AT+NWM={mode}") # For set, expect "OK"

    async def set_join_mode(self, mode=1):
        """Sets the network join mode after checking the current mode.

        Args:
            mode: 0 = ABP, 1 = OTAA (default).

        Returns: True on success or if already set, False on failure.
        """
        query_response = await self.send_at_command("AT+NJM=?", "AT+NJM=") # Expect response starting with AT+NJM=
        current_mode = -1
        if query_response:
            try:
                # Expected response: AT+NJM=<mode>\r\nOK\r\n
                mode_str = query_response.split("=")[1].strip("\r\nOK")
                current_mode = int(mode_str)
                utils.log_info(f"Current join mode from modem: {current_mode}")
            except (IndexError, ValueError) as e:
                utils.log_warning(f"Could not parse current join mode from '{query_response}': {e}")
        else:
            utils.log_warning("No response received for AT+NJM=? query.")

        if current_mode == mode:
            utils.log_info(f"Join mode already set to {mode}. Skipping.")
            return True
        else:
            utils.log_info(f"Setting join mode to {mode} (current: {current_mode})...")
            return await self.send_at_command_check(f"AT+NJM={mode}")

    async def set_class(self, class_type):
        """Sets the device class after checking the current class.

        Args:
            class_type: 'A' (default), 'B', or 'C'.

        Returns: True on success or if already set, False on failure.
        """
        if class_type.upper() not in ('A', 'B', 'C'):
            utils.log_error("Invalid LoRaWAN class. Must be A, B, or C.")
            return False

        query_response = await self.send_at_command("AT+CLASS=?", "AT+CLASS=") # Expect response starting with AT+CLASS=
        current_class = "" # Default to empty string if not parsed
        if query_response:
            try:
                # Expected response: AT+CLASS=<class_type>\r\nOK\r\n
                class_str = query_response.split("=")[1].strip("\r\nOK")
                current_class = class_str.upper() # Compare in uppercase
                utils.log_info(f"Current device class from modem: {current_class}")
            except IndexError as e: # No "=" found or other parsing issue
                utils.log_warning(f"Could not parse current class from '{query_response}': {e}")
        else:
            utils.log_warning("No response received for AT+CLASS=? query.")

        if current_class == class_type.upper():
            utils.log_info(f"Device class already set to {class_type.upper()}. Skipping.")
            return True
        else:
            utils.log_info(f"Setting device class to {class_type.upper()} (current: {current_class})...")
            return await self.send_at_command_check(f"AT+CLASS={class_type.upper()}")

    async def set_band(self, band=4):
        """Sets the active region after checking the current band.

        Args:
            band: Region/band number (e.g., 4 for EU868).

        Returns: True on success or if already set, False on failure.
        """
        query_response = await self.send_at_command("AT+BAND=?", "AT+BAND=") # Expect response starting with AT+BAND=
        current_band = -1
        if query_response:
            try:
                # Expected response: AT+BAND=<band_number>\r\nOK\r\n
                band_str = query_response.split("=")[1].strip("\r\nOK")
                current_band = int(band_str)
                utils.log_info(f"Current band from modem: {current_band}")
            except (IndexError, ValueError) as e:
                utils.log_warning(f"Could not parse current band from '{query_response}': {e}")
        else:
            utils.log_warning("No response received for AT+BAND=? query.")

        if current_band == band:
            utils.log_info(f"Band already set to {band}. Skipping.")
            return True
        else:
            utils.log_info(f"Setting band to {band} (current: {current_band})...")
            return await self.send_at_command_check(f"AT+BAND={band}")
    
    async def set_confirmed_mode(self, mode):
        """Sets the confirmed mode.

        Args:
            mode: This command is used to configure the uplink payload to be confirmed or unconfirmed type.

        Returns: True on success, False on failure.
        """
        
        self.confirmed = mode
        return await self.send_at_command_check(f"AT+CFM={mode}")

    async def set_dev_eui(self, dev_eui):
        """Sets the Device EUI.

        Args:
            dev_eui: The Device EUI string.

        Returns: True on success, False on failure.
        """
        return await self.send_at_command_check(f"AT+DEVEUI={dev_eui}")

    async def set_app_eui(self, app_eui):
        """Sets the Application EUI.

        Args:
            app_eui: The Application EUI string.

        Returns: True on success, False on failure.
        """
        return await self.send_at_command_check(f"AT+APPEUI={app_eui}")

    async def set_app_key(self, app_key):
        """Sets the Application Key.

        Args:
            app_key: The Application Key string.

        Returns: True on success, False on failure.
        """
        return await self.send_at_command_check(f"AT+APPKEY={app_key}")

    async def join_network(self, attempts=3, interval=8):
      """Joins the LoRaWAN network.

      Args:
          attempts: Number of join attempts.
          interval:  Join interval 

      Returns: True on success, False on failure.  Waits for +JOIN: Network joined
      """
      if not await self.send_at_command_check(f"AT+JOIN=1:0:{interval}:{attempts}", "OK"):
            return False
      # Now wait for the "Network joined" indication.  This can take some time.
      response = await self._wait_for_response("+EVT:JOINED", timeout=60000)  # Wait up to 60 seconds
      if response:
          utils.log_info("Successfully joined LoRaWAN network.")
          return True
      else:
          utils.log_error("Failed to join LoRaWAN network.")
          return False

    async def request_time(self, ):
        """Requests the current date and time.

        Args:
            enable: 0 = Disabled, 1 = Enabled (default).

        Returns: True on success, False on failure.
        """
        return await self.send_at_command_check(f"AT+TIMEREQ=1")

    async def send_uplink(self, port, data):
        """Sends data over the LoRaWAN network.

        Args:
            port: The application port.
            data: The data to send (as a hexadecimal string).

        Returns:
            True on success, False on failure.  Waits for '+SEND: OK'
        """
        if self.confirmed:
            response = await self.send_at_command(f"AT+SEND={port}:{data}", "+EVT:SEND_CONFIRMED_OK", timeout=4000, wait_full_timeout = True)  # Longer timeout for sending
        else:
            response = await self.send_at_command(f"AT+SEND={port}:{data}", "+EVT:TX_DONE", timeout=4000, wait_full_timeout = True)  # Longer timeout for sending
        if response:
            utils.log_info(f"Data sent successfully on port {port}.")
            return True
        else:
            utils.log_error(f"Failed to send data on port {port}.")
            return False
    
    def get_next_downlink(self):
        """
        Returns the oldest downlink from the queue and removes it.
        
        Returns:
            Dictionary with 'port' and 'data', or None if queue is empty.
        """
        if self.downlinks_queue:
            return self.downlinks_queue.pop(0)
        return None
    
    async def get_downlink_messages(self):
        """
        Retrieves and clears all pending downlinks, in the same generic
        shape used by the other transports (WiFi/NB-IoT): a list of dicts
        with 'topic' and 'message', so downlink_manager.py can process any
        transport the same way.

        LoRaWAN downlinks arrive as raw hex ('data'). If those bytes happen
        to be valid ASCII text (a manual SD/EV command), it's decoded to
        plain text. Otherwise the raw hex is kept in 'message' as-is, so it
        can still be fed straight into the LPP decoder as a config update.

        Returns:
            A list of dicts: [{'topic': 'port_10', 'message': 'SD1 ON'}, ...]
            Empty list if there are no pending downlinks.
        """
        messages = []
        # A single ATC+GETDL returns (and clears) everything the module has buffered,
        # so fetch once and then drain the local queue.
        if not await self.has_downlinks():
            return messages
        while self.downlinks_queue:
            downlink = self.get_next_downlink()
            if downlink['data'] is None:
                continue
            try:
                text = bytes.fromhex(downlink['data']).decode('utf-8')
            except Exception:
                text = downlink['data']  # Not text: keep as hex (binary LPP config payload).

            messages.append({'topic': f"port_{downlink['port']}", 'message': text})
        return messages
    
    async def _fetch_class_c_downlinks(self):
        """
        Queries the RAK3172 for buffered Class C downlinks using the custom ATC+GETDL command.
        """
        # Send the command and wait for the final OK response
        response = await self.send_at_command("ATC+GETDL", "OK", timeout=2000)
        
        if not response or "EMPTY" in response:
            return

        # The response will be returned as a multi-line string:
        # INDEX:1,PORT:10,DATA:AABBCC\r\nINDEX:2,PORT:10,DATA:DDEEFF\r\nOK
        lines = response.split('\r\n')
        for line in lines:
            if "INDEX:" in line and "PORT:" in line and "DATA:" in line:
                try:
                    # Split by commas: ['INDEX:1', 'PORT:10', 'DATA:AABBCC']
                    parts = line.split(',')
                    # Extract the value after the colon
                    port = parts[1].split(':')[1]
                    data = parts[2].split(':')[1].strip()
                    
                    utils.log_info(f"Buffered Downlink detected - Port: {port}, Data: <{len(data)} chars>")
                    self.downlinks_queue.append({'port': port, 'data': data.upper()})
                except Exception as e:
                    utils.log_error(f"Error parsing buffered downlink line '{_mask_at(line)}': {e}")

    async def has_downlinks(self):
        """Checks if there are any pending downlinks in the queue."""
        
        if self.lorawan_class == 2: #It's class C.
            try:
                await self._fetch_class_c_downlinks()
            except Exception as e:
                utils.log_error(f"Error checking class in has_downlinks: {e}")
        
        # 3. Return downlink buffer size
        return len(self.downlinks_queue) > 0
        
    async def get_network_time(self):
        """Gets the local time from the module.

        Returns:
            The local time as a string (format: hhmmss on MM/DD/YYYY), or None on failure.
        """
        response = await self.send_at_command("AT+LTIME=?", "AT+LTIME=", timeout=5000)
        if response:
            try:
                # Extract time string. Example response: "+LTIME: 04h36m00s on 11/27/2023"
                time_str = response.split("=")[1].strip()
                time_str = time_str.strip('\r\nOK')
                utils.log_info(f"Module local time: {time_str}")
                return time_str
            except (IndexError, ValueError) as e:
                utils.log_error(f"Error parsing time response: {e}, response: {response}")
                return None
        else:
            utils.log_error("Failed to get local time from LoRaWAN module.")
            return None

    async def enable_auto_sleep(self):
        """Enable RAK3172 auto sleep.  LPM makes the device sleep automatically after sending AT commands.

        Returns: True on success, False on failure.
        """
        return await self.send_at_command("AT+LPM=1")
    
    async def sleep(self):
        """Puts the module into sleep mode.

        Returns: True on success, False on failure.
        """
        return await self.send_at_command("AT+SLEEP")
        
    def modem_time_to_unix(self, time_str):
        """
        Converts the modem's time string (from AT+LTIME=?) to a Unix timestamp.

        Args:
            time_str: The time string in the format "hhmmss on MM/DD/YYYY".

        Returns:
            The Unix timestamp (seconds since 1970-01-01 00:00:00 UTC), or None
            if an error occurred.
        """
        try:
            # "04h36m00s on 11/27/2023"
            time_parts = time_str[:8].split("h")  # Split into hours, minutes, seconds
            hour = int(time_parts[0])
            minute = int(time_parts[1].split("m")[0]) # Correctly extract minutes
            second = int(time_parts[1].split("m")[1][:-1]) #Correctly extracts seconds

            date_parts = time_str[12:].split("/")
            
            month = int(date_parts[0])
            day = int(date_parts[1])
            year = int(date_parts[2])
            
            # Create a time tuple in *local* time (as required by mktime)
            local_time_tuple = (year, month, day, hour, minute, second, 0, 0)  # Weekday and yearday are ignored

            # Convert to seconds since epoch (local time)
            timestamp = time.mktime(local_time_tuple)
           
            return timestamp

        except (IndexError, ValueError) as e:
            utils.log_error(f"Error parsing time string from modem: {e}, string: {time_str}")
            return None

    async def connect(self, lorawan_class = "A", attempts = 1):
        """
        Configures and joins the LoRaWAN network using settings from config_manager.

        This is a convenience method that combines setting all the parameters and joining.
        It uses 'dynamic_config' from the config_manager for settings.

        Returns: True on success, False on failure.
        """

        # Load configuration from config_manager
        lorawan_config = config_manager.dynamic_config["communications"].get("lorawan", {})

        if not await self.send_at_command_check("AT"):
            return False

        # Set Network Mode (LoRaWAN)
        if not await self.set_network_mode(lorawan_config.get("network_mode", 1)):  # Default to LoRaWAN
            return False

        # Set Join Mode (OTAA or ABP)
        if not await self.set_join_mode(lorawan_config.get("join_mode", 1)):  # Default to OTAA
            return False

        # Set Class (A, B, or C)
        if not await self.set_class(lorawan_class):  # Default to Class A
            return False

        # Set Band
        if not await self.set_band(lorawan_config.get("band", 4)):  # Default to EU868
            return False

        # Set DEVEUI, APPEUI, and APPKEY
        if not await self.set_dev_eui(lorawan_config.get("dev_eui")):
            return False
        if not await self.set_app_eui(lorawan_config.get("app_eui")):
            return False
        if not await self.set_app_key(lorawan_config.get("app_key")):
            return False

        # Join the network
        if not await self.join_network(attempts = attempts):
            return False

        return True

    async def check_network_connection(self):
        """
        Checks if module is connected to the network.

        Returns:
            True if connected, False otherwise.
        """

        response = await self.send_at_command("AT+NJS=?", expected_response = 'AT+NJS')
        utils.log_info(f"LoRaWAN module response to NJS: {response}.")
        if response and ("AT+NJS=1" in response):
            utils.log_info("LoRaWAN module connected to the network.")
            return True

        return False
    
    async def reset(self):
        
        """
        Performs a soft reset of the nRF91 Series SiP

        Returns:
            True if reset was successful, False otherwise.
        """

        return await self.send_at_command_check("ATZ", "LoRaWAN", timeout=4000)