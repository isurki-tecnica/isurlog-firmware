# Changelog

## 2.0.9 - Unreleased

- **Low battery cutoff for Li-SOCl2 batteries**, which bypass the hardware one. With `"battery": {"type": "lisocl2", "cutoff_mv": 2600}` in `static_config.json`, a device that starts below the cutoff goes back to deep sleep for 6 hours, with the modem asleep, and resumes 200 mV above it. Devices without the `battery` block are not affected.
- Status LED: the low battery pattern starts at 3200 mV instead of 3600 mV with Li-SOCl2 batteries.
- NB-IoT/LTE-M: the network scan (`AT+COPS=?`) waits up to 6 minutes instead of 5.
- Theft alert: the status LED pattern used after a confirmed alarm kept the ULP coprocessor running for hours, raising the deep sleep current until the next reset (only with the debug LED enabled).

## 2.0.8 - Unreleased

Security changes for RED Delegated Regulation (EU) 2022/30 / EN 18031. Devices now need factory provisioning before use: see [Factory Security Provisioning](docs-site/docs/security-provisioning.md).

### Security

- **MQTT over NB-IoT/LTE-M can use TLS.** With the new `communications.mqtt.sec_tag` setting and port 8883, `AT#XMQTTCON` carries the `sec_tag` and the nRF9151 Serial LTE Modem connects over TLS with the broker certificate and hostname verified (`TLS_PEER_VERIFY_REQUIRED`). Both are set in the default configuration (`sec_tag` 1001). Without `sec_tag` or on another port, the device connects without TLS, as before, and logs a warning. The broker CA must be stored in the modem under that `sec_tag` with `AT%CMNG`.
- **MQTT over Wi-Fi verifies the broker certificate.** The client uses `ssl.SSLContext` with `CERT_REQUIRED`, the broker CA loaded from `config/mqtt_ca.der` (DER; path configurable with `communications.mqtt.ca_file`) and hostname checking. If the CA file is missing the device does not connect.
- **Serial console denies access without a PIN.** Previously the console was opened ("Access granted (Skip)") when no PIN was configured. Now access is denied and the device resets. Only a blank device (no `config/static_config.json` uploaded yet) keeps the console open, for factory provisioning.
- **No default BLE PIN.** Removed the `123456` fallback in `ble_manager` and in `aioble.security`. Without a configured PIN, BLE mode is not started and passkey requests are refused. The `static_config.json` template no longer carries a PIN either (`"pin": null`): set one per device before uploading it.
- **No credentials or GPS position in the log.** The UART prints the application log before the PIN is requested. The MQTT user and password, Wi-Fi password, LoRaWAN AppKey, GPS position, hex configuration downlinks and remote console input/output are now masked at every log level (`utils.mask*`). The log level itself is unchanged, so the traces are still complete for support.

### Migration

- NB-IoT/LTE-M devices updated from 2.0.7 or earlier have no `sec_tag` in `dynamic_config.json` and keep connecting without TLS. To move them to TLS, store the broker CA in the modem, then set `sec_tag` and port 8883 together: with port 8883 but no `sec_tag` they will not connect.
- Wi-Fi devices already used port 8883; they need `config/mqtt_ca.der` uploaded, or they will not reconnect.
- With TLS, the MQTT server setting must be the broker hostname that appears in its certificate.

### Other

- Isurnode digital outputs: the high condition of sensor 2 compared the value of sensor 1, and a missing sensor 1 value could reuse the one of another output.
- NB-IoT/LTE-M: the modem requests DNS servers with PCO instead of ePCO (`AT%XEPCO=0`). With ePCO some networks gave none, and the broker hostname could not be resolved.
- `src/modules/version.py` set to 2.0.8 (it still read 2.0.6 in the 2.0.7 tag).
