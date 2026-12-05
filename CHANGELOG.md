# Changelog

## 2.0.8 - Unreleased

Security changes for RED Delegated Regulation (EU) 2022/30 / EN 18031. Devices now need factory provisioning before use: see [Factory Security Provisioning](docs-site/docs/security-provisioning.md).

### Security

- **MQTT over NB-IoT/LTE-M uses TLS.** `AT#XMQTTCON` now always carries a `sec_tag`, so the nRF9151 Serial LTE Modem connects over TLS with the broker certificate and hostname verified (`TLS_PEER_VERIFY_REQUIRED`). New `communications.mqtt.sec_tag` setting (default 1001); default port 8883. The broker CA must be stored in the modem under that `sec_tag` with `AT%CMNG`.
- **MQTT over Wi-Fi verifies the broker certificate.** The client uses `ssl.SSLContext` with `CERT_REQUIRED`, the broker CA loaded from `config/mqtt_ca.der` (DER; path configurable with `communications.mqtt.ca_file`) and hostname checking. If the CA file is missing the device does not connect.
- **Serial console denies access without a PIN.** Previously the console was opened ("Access granted (Skip)") when no PIN was configured. Now access is denied and the device resets. Only a blank device (no `config/static_config.json` uploaded yet) keeps the console open, for factory provisioning.
- **No default BLE PIN.** Removed the `123456` fallback in `ble_manager` and in `aioble.security`. Without a configured PIN, BLE mode is not started and passkey requests are refused.

### Migration

- NB-IoT/LTE-M devices updated from 2.0.7 or earlier keep `"port": 1883` in `dynamic_config.json`: set port 8883 (downlink `setMQTTPort`) and store the broker CA in the modem (`sec_tag`) before or together with the update, or they will not reconnect.
- Wi-Fi devices already used port 8883; they need `config/mqtt_ca.der` uploaded, or they will not reconnect.
- The MQTT server setting must be the broker hostname that appears in its certificate.

### Other

- `src/modules/version.py` set to 2.0.8 (it still read 2.0.6 in the 2.0.7 tag).
