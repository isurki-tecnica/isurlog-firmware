# Security

How the ISURLOG is protected, how to configure and operate it securely, how security updates are delivered and how to report a vulnerability. For the factory provisioning of PINs and certificates (developers and integrators), see [3.1. Factory Security Provisioning](security-provisioning.md). For the regulatory information, see [Regulatory Compliance](regulatory-compliance.md).

The ISURLOG is designed to meet the cybersecurity requirements of the Radio Equipment Directive (Delegated Regulation (EU) 2022/30, standards EN 18031-1 and EN 18031-2), and Isurki is preparing it for the Cyber Resilience Act (Regulation (EU) 2024/2847).

## Security Features

| | |
| :--- | :--- |
| **MQTT (Wi-Fi and NB-IoT)** | Over TLS (port 8883) in the default configuration, with the broker certificate and hostname verified (firmware v2.0.8 or later). If the TLS connection fails, the device does not fall back to an unencrypted one. NB-IoT/LTE-M devices without a `sec_tag` configured, such as those updated from earlier versions, connect without TLS |
| **LoRaWAN** | OTAA activation with a unique AppKey per device; LoRaWAN AES-128 encryption and message integrity |
| **Serial console (UART)** | Protected by the device PIN. After 3 wrong attempts the device locks down and resets |
| **Bluetooth (BLE)** | Off by default: started on demand with the magnet (see [5. Datalogger Operation](datalogger-operation.md)). Pairing protected by the device PIN; if no PIN is configured, BLE is not started |
| **Device PIN** | Unique per device, loaded at the factory. There are no default or shared PINs |
| **Remote REPL** | Only for IsurDASH users who have the device in their account; never available over Bluetooth (see [6.9. Device Maintenance](isurdash-maintenance.md)) |
| **IsurDASH accounts** | Invitation-only, with a personal password chosen by each user (see [6.1. Access and Login](isurdash-access-login.md)) |
| **Firmware updates** | Official releases only, downloaded from the [GitHub Releases page](https://github.com/isurki-tecnica/isurlog-firmware/releases); each image is checked (SHA-256) before it is installed |
| **Open source** | The firmware source code is public (GPL-3.0) and can be audited by anyone |

## Secure Configuration and Operation

* **Keep the firmware up to date:** install the release marked **Latest** (see [Security Updates](#security-updates)).
* **Keep the device PIN confidential.** Anyone with the PIN and physical access to the device can open the serial console or pair over BLE. If a PIN may have been disclosed, contact tecnica@isurki.com.
* **Restrict physical access:** install the ISURLOG where unauthorized people cannot open the enclosure. Enable the vandalism alarm (accelerometer) to be warned if the device is moved or tampered with (see [1.8. Internal Sensors and Diagnostics](sensor-connections.md#18-internal-sensors-and-diagnostics)).
* **Own MQTT broker:** if the device sends data to your own broker, use a broker certificate issued for its hostname and provision the CA as described in [3.1. Factory Security Provisioning](security-provisioning.md).
* **Manage IsurDASH users:** give each person their own account, and remove the accounts of people who no longer need access (see [6.6. Users](isurdash-users.md)).

### Decommissioning and Transfer

Before handing an ISURLOG over to a third party, sending it for repair or disposing of it, restore its factory configuration with **Reset de fábrica** in IsurDASH (see [6.9. Device Maintenance](isurdash-maintenance.md)), and remove it from your IsurDASH account. For disposal, see [Regulatory Compliance](regulatory-compliance.md#disposal-and-recycling).

## Security Updates

* Security fixes are published as new firmware releases on the [GitHub Releases page](https://github.com/isurki-tecnica/isurlog-firmware/releases), with their changes listed in the release notes and in the **Novedades Isurlog** tab of IsurDASH (see [6.2. Dashboard](isurdash-dashboard.md)).
* Updates are free of charge and do not require any subscription. They are installed over the air (**Remoto**) or through the serial port from IsurDASH (see [6.9. Device Maintenance](isurdash-maintenance.md#firmware-update)).
* **Support period:** Isurki provides security updates for each ISURLOG for at least **5 years** from the date it is placed on the market.

!!! warning "Updating devices from versions earlier than 2.0.8"
    NB-IoT/LTE-M devices updated from an earlier version keep connecting without TLS until the certificates are stored in the modem and the broker hostname (instead of its IP address), `sec_tag` and port 8883 are configured — see [3.1.2 MQTT over NB-IoT/LTE-M](security-provisioning.md#312-mqtt-over-nb-iotlte-m-nrf9151).

## Reporting a Vulnerability

If you believe you have found a security vulnerability in the ISURLOG, its firmware or IsurDASH, please report it privately by email to **tecnica@isurki.com**, with the subject **SECURITY**. Do not open a public GitHub issue.

Include, where possible:

* The affected model (Isurlog, Isurlog-NB or Isurlog-LR) and the firmware version.
* A description of the vulnerability and its possible impact.
* The steps to reproduce it, or a proof of concept.
* How to contact you.

What Isurki does with the report:

1. Acknowledges receipt within **5 working days**.
2. Assesses the report and keeps you informed of the progress.
3. Publishes a fix as soon as possible and announces it in the release notes, crediting you if you wish.

Please give Isurki a reasonable time to publish a fix before disclosing the vulnerability publicly.

## Security Advisories

Vulnerabilities fixed in published releases:

| Firmware | Fixed issues |
| :--- | :--- |
| **v2.0.8** | MQTT over NB-IoT/LTE-M now supports TLS with server verification, enabled in the default configuration (previously unencrypted, port 1883). MQTT over Wi-Fi now verifies the broker certificate. The serial console no longer allows access when no PIN is configured. The default BLE PIN has been removed |
