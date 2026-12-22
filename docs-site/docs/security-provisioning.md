# 3.1. Factory Security Provisioning

From firmware **2.0.8**, the default configuration uses MQTT over TLS with the broker certificate verified, and there is no default PIN for the serial console or BLE. Every new device therefore needs the items below loaded at the factory, **before** it leaves production. A device missing any of them will not connect (MQTT), will not advertise (BLE) or will refuse the console (UART).

| Item | Where | Needed for |
|---|---|---|
| Per-device PIN | `config/static_config.json` → `"pin"` | UART console, BLE pairing |
| Broker CA certificate (PEM) | nRF9151 modem, `sec_tag` 1001 (`AT%CMNG`) | MQTT over NB-IoT/LTE-M |
| Broker CA certificate (DER) | ESP32 flash, `config/mqtt_ca.der` | MQTT over Wi-Fi |

## 3.1.1 Per-device PIN

Set a unique 6-digit `"pin"` in `config/static_config.json` before uploading the `/app` folder ([3. Flashing and Application Upload](flashing-application-upload.md)). The PIN must not be a value shared between devices (do not ship the `123456` example of the repository).

* **Serial console:** on a blank device (no `config/static_config.json` on the filesystem yet) the console stays open so the application and configuration can be uploaded. As soon as `config/static_config.json` exists, the console asks for the PIN; if the file has no PIN (or cannot be read) access is **denied** and the device resets. Upload the configuration with the correct PIN in the same session.
* **BLE:** if no PIN is configured, BLE mode is not started (no advertising, no pairing).

## 3.1.2 MQTT over NB-IoT/LTE-M (nRF9151)

TLS is used when `sec_tag` is set **and** the port is 8883. The firmware then sends `AT#XMQTTCON=1,"<user>","<passwd>","<url>",<port>,<sec_tag>`, and the Serial LTE Modem connects over TLS with `TLS_PEER_VERIFY_REQUIRED` and checks the broker hostname against its certificate.

* `communications.mqtt.port`: **8883** in the default configuration.
* `communications.mqtt.sec_tag`: **1001** in the default configuration. Without this key, or on another port, the device connects **without TLS** and logs a warning.
* `communications.mqtt.ip`: must be the broker **hostname** that appears in its certificate (not a bare IP address, unless the certificate includes it).

Store the CA certificate that signed the broker certificate in the modem under that `sec_tag`. Credentials can only be written with the modem offline:

```
AT+CFUN=4
AT%CMNG=0,1001,0,"-----BEGIN CERTIFICATE-----
MIID...
-----END CERTIFICATE-----"
AT%CMNG=1,1001
AT+CFUN=0
```

* `AT%CMNG=0,<sec_tag>,0,"<PEM>"`: write (opcode 0) a root CA certificate (type 0).
* `AT%CMNG=1,1001` lists what is stored under the tag, to check it.

The commands can be sent through the ESP32 console (with the modem enabled) or directly to the nRF9151 with the *Cellular Monitor* certificate manager in nRF Connect for Desktop. The certificate stays in the modem's non-volatile storage; it only has to be written again if the broker CA changes.

!!! warning "Devices already in the field"
    NB-IoT/LTE-M devices updated from an earlier version have no `sec_tag` in their `dynamic_config.json`, so they keep connecting without TLS. To move one to TLS, provision the CA in the modem first, and then set `sec_tag` and port 8883 together. Do not change only the port: with 8883 and no `sec_tag` the device will not connect.

## 3.1.3 MQTT over Wi-Fi (ESP32)

The Wi-Fi MQTT client always uses TLS (port 8883), verifies the broker certificate (`CERT_REQUIRED`) and checks the hostname (`communications.mqtt.ip`).

Store the broker CA certificate in DER format at `config/mqtt_ca.der` (another path can be set with `communications.mqtt.ca_file`):

```
openssl x509 -in ca.pem -outform der -out mqtt_ca.der
```

and upload it with the rest of the `/app/config` files. If the file is missing, the device logs an error and does not connect (it never falls back to an unverified connection).

!!! note
    Certificate validation can depend on the device clock (certificate validity dates). Make sure the RTC is set (NTP/network time) before the first connection.
