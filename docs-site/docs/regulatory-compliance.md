# Regulatory Compliance

The regulatory information for the ISURLOG in one place: the manufacturer, the EU declaration of conformity, the radio frequency bands and maximum transmit power, RF exposure, and how to dispose of the device and its batteries. For the cybersecurity information (security updates, vulnerability reporting), see [Security](security.md).

## Manufacturer

| | |
| :--- | :--- |
| **Manufacturer** | Isurki S.L. |
| **Address** | Gabiria 2, 1-P, 20305 Irun (Gipuzkoa), Spain |
| **Phone** | (+34) 943-635437 |
| **Email** | tecnica@isurki.com |
| **Web** | [www.isurki.com](https://www.isurki.com) |

## EU Declaration of Conformity

Hereby, Isurki S.L. declares that the radio equipment type ISURLOG (models Isurlog, Isurlog-NB and Isurlog-LR) is in compliance with Directive 2014/53/EU. The full text of the EU declaration of conformity is available at the following internet address: [https://docs.isurlog.isurki.com/regulatory-compliance/](https://docs.isurlog.isurki.com/regulatory-compliance/)

* **Download:** [EU Declaration of Conformity — ISURLOG, Revision 3, 22 December 2026 (PDF)](downloads/ISURLOG_EU_DoC.pdf)

| | |
| :--- | :--- |
| **Models** | Isurlog (Wi-Fi/BLE), Isurlog-NB (+ LTE-M/NB-IoT and GPS), Isurlog-LR (+ LoRaWAN) |
| **Hardware version** | v3.4 |
| **Firmware version** | v2.0.8 or later |
| **Units covered** | All units manufactured with firmware v2.0.8 or later, from batch 7rzew onwards |
| **Union legislation** | Directive 2014/53/EU (RED), including the cybersecurity requirements of Article 3(3)(d) and (e) made applicable by Delegated Regulation (EU) 2022/30; Directive 2011/65/EU (RoHS), as amended by Delegated Directive (EU) 2015/863 |
| **Conformity assessment** | Annex II of Directive 2014/53/EU (Module A, internal production control) |
| **Marking** | CE, on the external label together with the model, the serial number and the manufacturer's name and address |

!!! warning "Conditions of conformity"
    The conformity of the ISURLOG was assessed as described in this documentation, with the batteries and power supplies specified by Isurki and the antennas listed in the declaration. Connecting sensors, cables and power as explained here is part of the normal installation. If a different antenna is fitted or the hardware is modified, whoever makes the change is responsible for ensuring that the equipment still complies; an antenna with a higher gain can exceed the legal transmit power limits.

    The firmware is open source. Firmware compiled or modified by third parties is **not** covered by the declaration of conformity: the person who modifies it and places the device on the market takes over the manufacturer's obligations. Only the releases published by Isurki on the [GitHub Releases page](https://github.com/isurki-tecnica/isurlog-firmware/releases) are covered.

## Radio Frequency Bands and Maximum Transmit Power

Every unit has the ESP32 radio (Wi-Fi and Bluetooth). The Isurlog-NB and Isurlog-LR models add one more radio, fixed at build time; the two are never fitted together (see [Technical Specifications](technical-specifications.md#connectivity)).

| Radio | Models | Frequency band | Maximum transmit power |
| :--- | :--- | :--- | :--- |
| **Wi-Fi** 802.11 b/g/n | All | 2400–2483.5 MHz | 19.91 dBm EIRP |
| **Bluetooth** | All | 2400–2483.5 MHz | 11.23 dBm EIRP |
| **LTE Cat-M1 (LTE-M) and Cat-NB (NB-IoT)** | Isurlog-NB | LTE bands B1, B3, B8, B20, B28 | 23 dBm (power class 3); ≤ 28.2 dBm EIRP with the supplied antenna |
| **LoRaWAN** | Isurlog-LR | 863–870 MHz (EU868) | ≤ 14 dBm ERP (16.15 dBm EIRP) |

The Isurlog-NB also has a GNSS receiver (GPS L1, 1575.42 MHz). It only receives; it does not transmit. It is off by default and is used only to obtain the position sent with the [vandalism alert](reference-parameters.md#vandalism-alert-alarmas-por-vandalismo).

## RF Exposure

!!! warning "Minimum distance"
    Install the ISURLOG so that there is a minimum distance of **20 cm** between the antennas and any person. The ISURLOG is designed for fixed installation; it is not intended to be worn or used close to the body.

## Disposal and Recycling

### The Device (WEEE)

The crossed-out wheeled bin symbol on the product or its label means that the ISURLOG is electrical and electronic equipment and must not be disposed of with household waste (Directive 2012/19/EU on waste electrical and electronic equipment, WEEE).

* At the end of its life, take the device to an authorized collection point for electrical and electronic equipment, or return it to Isurki.
* **Remove the batteries first** (see [4.3. Battery Removal and Insertion](installation-commissioning.md#43-battery-removal-and-insertion)) and dispose of them separately, as described below.
* Before handing the device over for disposal or to a third party, restore its factory configuration (see [Security](security.md#decommissioning-and-transfer)).

### Batteries

Used batteries must be managed in accordance with Regulation (EU) 2023/1542 concerning batteries and waste batteries and with the applicable national regulations.

* Do not dispose of batteries with household waste. Take them to an authorized selective collection point, or return them to Isurki.
* ISURKI is a member of European Recycling Platform (ERP), battery certificate n° 4598.

For the battery safety instructions, see [4.1. Safety Warnings (Lithium Batteries)](installation-commissioning.md#41-safety-warnings-lithium-batteries).

## Technical Documentation

The technical documentation of the ISURLOG (safety, RF exposure and EMC assessment, cybersecurity assessment, radio module certificates and supplier declarations) is kept by Isurki S.L. at the address above and is available to the market surveillance authorities on request.
