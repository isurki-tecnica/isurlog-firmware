# src/modules/rtc_memory.py

# Copyright (C) 2026 ISURKI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# SPDX-License-Identifier: GPL-3.0-or-later

from machine import RTC
from modules import utils
from modules.config_manager import config_manager

class RTC_Memory:
    def __init__(self, max_payload_size = 256):
        self.rtc = RTC()
        # --- CONFIGURATION ---
        self.COUNTER_ADDR = 0
        self.ALARM_FLAG_ADDR = 4  # <-- NEW: 1 byte for the alarm status flag
        self.MANUAL_EV_FLAG_ADDR = 5  # <-- NEW: 1 byte for the mnaual EV control status flag
        self.MANUAL_SD_FLAG_ADDR = 6  # <-- NEW: 1 byte for the mnaual SD control status flag
        
        self.EV0_STATE_ADDR = 7  # <-- NEW: 1 byte for EV0 state
        self.EV1_STATE_ADDR = 8  # <-- NEW: 1 byte for EV1 state
        self.EV2_STATE_ADDR = 9  # <-- NEW: 1 byte for EV2 state
        self.EV3_STATE_ADDR = 10  # <-- NEW: 1 byte for EV3 state
        
        self.LAST_RTC_SYNC_ADDR = 11  # <-- NEW: 4 bytes, unix timestamp since last time sinc.
        
        self.BATTERY_CUTOFF_FLAG_ADDR = 15  # 1 byte: low battery cutoff active (see battery_monitor.py)
        
        self.PAYLOAD_START_ADDR = 16 # <-- MODIFIED: Payloads now start at byte 8 to leave space for counter and alarm flag (4+1+1+2 padding)
        self.PAYLOAD_SLOT_SIZE = max_payload_size
        
        # Documented write limit for rtc.memory() on ESP32
        self.RTC_BUFFER_LIMIT = 2048

        # Calculate the maximum number of payloads that fit in the 2KB buffer
        self.max_possible_payloads = (self.RTC_BUFFER_LIMIT - self.PAYLOAD_START_ADDR) // self.PAYLOAD_SLOT_SIZE
        
        # Read the desired accumulator value from the configuration
        self.n_cycles = config_manager.get_dynamic("general", "register_acumulator", default=5)

        # Enforce the limit if the user's configuration exceeds it
        if self.n_cycles > self.max_possible_payloads:
            utils.log_warning(f"Configured accumulator ({self.n_cycles}) exceeds 2KB RTC write limit for slot size {self.PAYLOAD_SLOT_SIZE}.")
            self.n_cycles = self.max_possible_payloads
            utils.log_warning(f"Accumulator has been limited to {self.n_cycles}.")
        
        self.TOTAL_BUFFER_SIZE = self.PAYLOAD_START_ADDR + (self.max_possible_payloads * self.PAYLOAD_SLOT_SIZE)
        
    def get_alarm_flag(self):
        """Reads the alarm status flag from the last transmission."""
        buffer = self.rtc.memory()
        if len(buffer) < 5:
            return False
        return buffer[self.ALARM_FLAG_ADDR] == 1

    def set_alarm_flag(self, status: bool):
        """Sets the alarm status flag in RTC memory."""
        buffer = self._get_buffer()
        buffer[self.ALARM_FLAG_ADDR] = 1 if status else 0
        self.rtc.memory(buffer)
        
    def get_battery_cutoff_flag(self):
        """True if the last boot went back to sleep because of the low battery cutoff."""
        buffer = self.rtc.memory()
        if len(buffer) <= self.BATTERY_CUTOFF_FLAG_ADDR:
            return False
        return buffer[self.BATTERY_CUTOFF_FLAG_ADDR] == 1

    def set_battery_cutoff_flag(self, status: bool):
        """Sets the low battery cutoff flag in RTC memory."""
        buffer = self._get_buffer()
        buffer[self.BATTERY_CUTOFF_FLAG_ADDR] = 1 if status else 0
        self.rtc.memory(buffer)

    def get_last_rtc_sync(self):
        """Reads the unix timestamp of the last successful RTC sync. Returns 0 if never synced (or lost on power-on reset)."""
        buffer = self.rtc.memory()
        if len(buffer) < self.LAST_RTC_SYNC_ADDR + 4:
            return 0
        return int.from_bytes(buffer[self.LAST_RTC_SYNC_ADDR:self.LAST_RTC_SYNC_ADDR + 4], 'little')

    def set_last_rtc_sync(self, unix_time):
        """Stores the unix timestamp of a just-completed RTC sync."""
        buffer = self._get_buffer()
        buffer[self.LAST_RTC_SYNC_ADDR:self.LAST_RTC_SYNC_ADDR + 4] = int(unix_time).to_bytes(4, 'little')
        self.rtc.memory(buffer)

    def rtc_resync_due(self, current_unix_time, interval_s):
        """True if more than interval_s has elapsed since the last RTC sync, or if it never happened."""
        last_sync = self.get_last_rtc_sync()
        if last_sync == 0:
            return True
        return (current_unix_time - last_sync) >= interval_s
        
    def get_manual_ev_flag(self):
        """Reads the manual EV control status flag from the last transmission."""
        buffer = self.rtc.memory()
        if len(buffer) < 5:
            return False
        return buffer[self.MANUAL_EV_FLAG_ADDR] == 1

    def set_manual_ev_flag(self, status: bool):
        """Sets the manual EV control status flag in RTC memory."""
        buffer = self._get_buffer()
        buffer[self.MANUAL_EV_FLAG_ADDR] =  1 if status else 0
        self.rtc.memory(buffer)
        
    def get_ev_state(self, channel):
        """Reads the EV state"""
        buffer = self.rtc.memory()
        if len(buffer) < 5:
            return False
        return buffer[self.EV0_STATE_ADDR + channel]
    
    def set_ev_state(self, channel, status):
        """Sets the last EV stae."""
        buffer = self._get_buffer()
        buffer[self.EV0_STATE_ADDR+ channel] = status
        self.rtc.memory(buffer)

    def _get_buffer(self):
        """Internal helper to get/initialize the RTC buffer."""
        buffer = self.rtc.memory()
        # If the buffer does not have the expected size (e.g., on first boot), it gets "formatted".
        if len(buffer) != self.TOTAL_BUFFER_SIZE:
            new_buffer = bytearray(self.TOTAL_BUFFER_SIZE)
            self.rtc.memory(new_buffer)
            return new_buffer
        return bytearray(buffer)

    def get_counter(self):
        """Reads the counter from the RTC buffer."""
        buffer = self.rtc.memory() 
        if len(buffer) < 4:
            return 0
        return int.from_bytes(buffer[0:4], 'little')

    def store_payload(self, payload):
        """Stores a payload in its predefined slot."""
        counter = self.get_counter()
        if counter >= self.max_possible_payloads:
            utils.log_error(f"RTC memory is full: counter: {counter} max_possible_payloads: {self.max_possible_payloads}")
            return False

        if isinstance(payload, str):
            payload = payload.encode('utf-8')
        payload += b'\x00' # Add null terminator

        if len(payload) > self.PAYLOAD_SLOT_SIZE:
            utils.log_error(f"Payload too large: {len(payload)} bytes (max {self.PAYLOAD_SLOT_SIZE})")
            return False

        buffer = self._get_buffer()
        offset = self.PAYLOAD_START_ADDR + (counter * self.PAYLOAD_SLOT_SIZE)
        
        # Modify the buffer in RAM
        buffer[offset : offset + len(payload)] = payload
        counter += 1
        buffer[0:4] = counter.to_bytes(4, 'little')
        
        # Write the entire modified buffer back
        self.rtc.memory(buffer)
        
        utils.log_info(f"Stored payload in RTC memory. Cycle {counter} of {self.n_cycles}")
        return True

    def get_payloads(self):
        """Retrieves all stored payloads."""
        payloads = []
        counter = self.get_counter()
        buffer = self.rtc.memory() # Read the buffer once

        for i in range(counter):
            offset = self.PAYLOAD_START_ADDR + (i * self.PAYLOAD_SLOT_SIZE)
            slot_data = buffer[offset : offset + self.PAYLOAD_SLOT_SIZE]
            
            end_index = slot_data.find(b'\x00')
            if end_index != -1:
                payload_str = slot_data[:end_index].decode('utf-8')
                payloads.append(payload_str)
        return payloads

    def clear_memory(self):
        """Formats and clears the RTC memory buffer, preserving the last alarm state."""
        # We only clear the counter, not the whole buffer, to remember the alarm flag
        buffer = self._get_buffer()
        buffer[0:4] = (0).to_bytes(4, 'little')
        # Also clear the payload area for safety
        payloads_area = bytearray(self.TOTAL_BUFFER_SIZE - self.PAYLOAD_START_ADDR)
        buffer[self.PAYLOAD_START_ADDR:] = payloads_area
        self.rtc.memory(buffer)
        utils.log_info("RTC payloads cleared.")

    def should_transmit(self):
        """Checks if it is time to transmit."""
        return self.get_counter() >= self.n_cycles - 1 #-1 because when this functions executes, the last payload is still pending to add to RTC mem.
