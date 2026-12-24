# 3.1. Factory Security Provisioning

From firmware **2.0.8**, the default configuration uses MQTT over TLS with the broker certificate verified, and there is no default PIN for the serial console or BLE. Every new device therefore needs the items below loaded at the factory, **before** it leaves production. A device missing any of them will not connect (MQTT), will not advertise (BLE) or will refuse the console (UART).

| Item | Where | Needed for |
|---|---|---|
| Per-device PIN | `config/static_config.json` → `"pin"` | UART console, BLE pairing |
| Broker CA certificate (PEM) | nRF9151 modem, `sec_tag` 1001 (`AT%CMNG`) | MQTT over NB-IoT/LTE-M |
| Client certificate and private key (PEM), unique to each device | nRF9151 modem, same `sec_tag` | MQTT over NB-IoT/LTE-M, only if the broker requires client certificates |
| Broker CA certificate (DER) | ESP32 flash, `config/mqtt_ca.der` | MQTT over Wi-Fi |

## 3.1.1 Per-device PIN

Set a unique 6-digit `"pin"` in `config/static_config.json` before uploading the `/app` folder ([3. Flashing and Application Upload](flashing-application-upload.md)). The PIN must not be a value shared between devices (the repository template has none: `"pin": null`).

* **Serial console:** on a blank device (no `config/static_config.json` on the filesystem yet) the console stays open so the application and configuration can be uploaded. As soon as `config/static_config.json` exists, the console asks for the PIN; if the file has no PIN (or cannot be read) access is **denied** and the device resets. Upload the configuration with the correct PIN in the same session.
* **BLE:** if no PIN is configured, BLE mode is not started (no advertising, no pairing).

## 3.1.2 MQTT over NB-IoT/LTE-M (nRF9151)

TLS is used when `sec_tag` is set **and** the port is 8883. The firmware then sends `AT#XMQTTCON=1,"<user>","<passwd>","<url>",<port>,<sec_tag>`, and the Serial LTE Modem connects over TLS with `TLS_PEER_VERIFY_REQUIRED` and checks the broker hostname against its certificate.

* `communications.mqtt.port`: **8883** in the default configuration.
* `communications.mqtt.sec_tag`: **1001** in the default configuration. Without this key, or on another port, the device connects **without TLS** and logs a warning.
* `communications.mqtt.ip`: must be the broker **hostname** that appears in its certificate (not its IP address). Otherwise the modem rejects the broker certificate.

The modem stores under that `sec_tag`:

* The **CA certificate** that signed the broker certificate. Always required.
* The **client certificate and its private key**, only if the broker requires client certificates (in Mosquitto, `require_certificate true`). They must be unique to each device and signed by a CA the broker trusts.

The [`tools/load_certificate.py`](https://github.com/isurki-tecnica/isurlog-firmware/blob/main/tools/load_certificate.py) script stores them and tests the connection. Stop `main.py` with Ctrl-C, fill in the values at the top of the script and run it on the device from the editor (for example, Thonny).

!!! danger "Private key"
    Once filled in, the script contains the device's private key and the MQTT password. It must not be uploaded to a repository or left on the device.

These are the commands it sends to the modem. Credentials can only be written with the modem offline:

```
AT+CFUN=4
AT%CMNG=0,1001,0,"-----BEGIN CERTIFICATE-----
MIID...
-----END CERTIFICATE-----"
AT%CMNG=0,1001,1,"<client certificate>"
AT%CMNG=0,1001,2,"<client private key>"
AT%CMNG=1,1001
AT+CFUN=0
```

* `AT%CMNG=0,<sec_tag>,<type>,"<PEM>"`: writes (opcode 0) a credential. Types: 0 = CA certificate, 1 = client certificate, 2 = client private key.
* `AT%CMNG=1,1001` lists what is stored under the tag, to check it.

The credentials can also be written directly to the nRF9151 with the *Cellular Monitor* certificate manager in nRF Connect for Desktop. They stay in the modem's non-volatile storage; they only have to be written again if they change.

!!! warning "Devices already in the field"
    NB-IoT/LTE-M devices updated from an earlier version have no `sec_tag` in their `dynamic_config.json`, so they keep connecting without TLS. To move one to TLS, store the certificates in the modem first, and then set together the broker hostname in `ip` (instead of its IP address), `sec_tag` and port 8883. With only some of them changed, the device will not connect.

## 3.1.3 MQTT over Wi-Fi (ESP32)

The Wi-Fi MQTT client always uses TLS (port 8883), verifies the broker certificate (`CERT_REQUIRED`) and checks the hostname (`communications.mqtt.ip`).

Store the broker CA certificate in DER format at `config/mqtt_ca.der` (another path can be set with `communications.mqtt.ca_file`):

```
openssl x509 -in ca.pem -outform der -out mqtt_ca.der
```

and upload it with the rest of the `/app/config` files. If the file is missing, the device logs an error and does not connect (it never falls back to an unverified connection).

!!! warning "Client certificates"
    The Wi-Fi client does not support client certificates, so it cannot connect to a broker that requires them.

!!! note
    Certificate validation can depend on the device clock (certificate validity dates). Make sure the RTC is set (NTP/network time) before the first connection.
