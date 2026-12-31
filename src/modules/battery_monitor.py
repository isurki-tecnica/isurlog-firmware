# src/modules/battery_monitor.py
# Copyright (C) 2026 ISURKI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# SPDX-License-Identifier: GPL-3.0-or-later

import time
from machine import ADC, Pin
from modules import utils
from modules.config_manager import config_manager

# Software cutoff for non-rechargeable Li-SOCl2 batteries, which bypass the
# hardware one (DW01A). Configured in static_config.json:
#   "battery": {"type": "lisocl2", "cutoff_mv": 2600}
CUTOFF_DEFAULT_MV = 2600
CUTOFF_MIN_MV = 2600        # The MAX17048 only works down to 2.5V
CUTOFF_MAX_MV = 3300        # Above this, a healthy battery (3.6V) could be cut off
CUTOFF_HYSTERESIS_MV = 200  # The battery recovers at rest: extra voltage required to resume
CUTOFF_SLEEP_S = 6 * 3600   # Time between checks while cut off
CUTOFF_READINGS = 3
VALID_READING_MIN_MV = 1800 # The board can't run below this: a lower value is a bad reading

def is_lisocl2():
    """True if the device runs on non-rechargeable Li-SOCl2 batteries."""
    return config_manager.get_static("battery", "type") == "lisocl2"

def get_cutoff_mv():
    """Configured cutoff voltage, or the default one if missing or out of range."""
    cutoff = config_manager.get_static("battery", "cutoff_mv", default=CUTOFF_DEFAULT_MV)
    if isinstance(cutoff, (int, float)) and CUTOFF_MIN_MV <= cutoff <= CUTOFF_MAX_MV:
        return cutoff
    utils.log_error(f"Invalid battery cutoff_mv: {cutoff}. Using {CUTOFF_DEFAULT_MV}mV.")
    return CUTOFF_DEFAULT_MV

def battery_cutoff_active(rtc_memory):
    """
    Decides at boot whether the battery is too low to run. Always False unless
    the battery type is "lisocl2".

    Only the MAX17048 is used: the ADC fallback pin (39) is a digital input on
    current boards. Without a valid reading the previous state is kept, so a
    fuel gauge failure never stops a device that was running.

    Returns:
        True if the device must go back to sleep, False otherwise.
    """
    if not is_lisocl2():
        return False

    was_cut_off = rtc_memory.get_battery_cutoff_flag()
    threshold = get_cutoff_mv() + (CUTOFF_HYSTERESIS_MV if was_cut_off else 0)

    from lib.max1704x import max1704x
    gauge = max1704x()
    voltage = None

    # A single good reading is enough to run: a Li-SOCl2 cell can drop briefly
    # after a long rest (passivation).
    for i in range(CUTOFF_READINGS):
        if i:
            time.sleep_ms(500)
        try:
            reading = gauge.getVCell()
        except OSError:
            continue
        if reading < VALID_READING_MIN_MV:
            continue
        voltage = reading if voltage is None else max(voltage, reading)
        if voltage >= threshold:
            break

    if voltage is None:
        utils.log_error("Battery cutoff: no valid voltage reading, keeping the previous state.")
        return was_cut_off

    cut_off = voltage < threshold
    if cut_off != was_cut_off:
        rtc_memory.set_battery_cutoff_flag(cut_off)
    if cut_off:
        utils.log_warning(f"Battery cutoff: {voltage:.0f}mV is below {threshold}mV.")
    return cut_off

class BatteryMonitor:
    """
    Monitors the battery voltage connected to a specified ADC pin on the ESP32.
    """
    def __init__(self, adc_pin=39, attenuation=ADC.ATTN_6DB):
        """
        Initializes the BatteryMonitor.

        Args:
            adc_pin: The ADC pin number connected to the battery voltage divider.  Defaults to 39.
            attenuation: The ADC attenuation.  Defaults to ADC.ATTN_6DB.  Valid values are:
                         ADC.ATTN_0DB (0dB attenuation, 0-1.1V input range)
                         ADC.ATTN_2_5DB (2.5dB attenuation, 0-1.5V input range)
                         ADC.ATTN_6DB (6dB attenuation, 0-2.2V input range)
                         ADC.ATTN_11DB (11dB attenuation, 0-3.9V input range)
        """
        try:
            # ADC pin initialization and attenuation setting
            self.adc = ADC(Pin(adc_pin))
            self.adc.atten(attenuation)  # Set attenuation
            self.adc.width(ADC.WIDTH_11BIT) # 11-bit resolution
            utils.log_info(f"Battery monitor initialized on pin {adc_pin} with {attenuation} attenuation.")

        except Exception as e:
            utils.log_error(f"Failed to initialize BatteryMonitor: {e}")
            self.adc = None #Set adc object to none if fails

    def read_voltage(self):
        """
        Reads and returns the battery voltage.

        Returns:
            The battery voltage in volts, or None if an error occurred.
        """

        if self.adc is None: #If there was an error on initialization.
            utils.log_error("Battery monitor not initialized. Check the pin and attenuation settings.")
            return None

        try:
            adc_value = self.adc.read_uv()  # This method uses the known characteristics of the ADC and per-package eFuse value
            #Voltage Calculation with a 6dB attenuation, 
            #taking in consideration a voltage divider made by 2 resistors 5.9M and 3.6M
            voltage = int(adc_value * (9.5 / 3600) )

            utils.log_info(f"Raw ADC value: {adc_value}, Calculated voltage: {voltage}mV")

            return voltage

        except Exception as e:
            utils.log_error(f"Error reading battery voltage: {e}")
            return None  # Return None on error