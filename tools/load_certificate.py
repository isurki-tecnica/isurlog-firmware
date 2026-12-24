# load_certificate.py - runs ON THE DEVICE (NB-IoT/LTE-M, firmware 2.0.8 or later).
#
# Stores the MQTT TLS certificates in the nRF9151 modem and tests the connection.
# See docs-site/docs/security-provisioning.md
#
# Stop main.py with Ctrl-C, fill in the values below and run this file from the
# editor (e.g. Thonny, F5). Once filled in it holds the device's private key and
# the MQTT password: don't commit it and don't leave it on the device.

from modules import nb_iot
import asyncio

SEC_TAG = 1001  # Same as communications.mqtt.sec_tag in dynamic_config.json

# CA that signed the broker certificate (the same for every device)
CA_CERT = """-----BEGIN CERTIFICATE-----
...
-----END CERTIFICATE-----"""

# Only if the broker requires client certificates (different for each device).
# Paste them like CA_CERT, or leave None.
CLIENT_CERT = None
CLIENT_KEY = None

# Connection test
MQTT_HOST = "mqtt.example.com"  # Hostname in the broker certificate, not its IP address
MQTT_PORT = 8883
MQTT_USER = ""
MQTT_PASSWD = ""
MQTT_CLIENT_ID = "c-000"

nb = nb_iot.NBIoT(uart_id=2, tx_pin=4, rx_pin=2, baudrate=115200)

async def at(cmd, expected="OK", timeout=2000):
    # Written straight to the UART so the private key doesn't end up in the log
    nb._service_rx(keep_lines=False)
    nb.uart.write(cmd + "\r\n")
    r = await nb._wait_for_response(expected, timeout)
    print(cmd.split(',"')[0], "->", r)  # None = error or no answer
    await asyncio.sleep_ms(500)
    return r

async def main():
    await nb.wake_up()  # main.py may have left the modem asleep

    await at("AT+CFUN=4")  # Certificates can only be written with the modem offline
    await at("AT%XEPCO=0")  # Without this some networks give no DNS server

    # Types: 0 = CA, 1 = client certificate, 2 = client private key
    for cert_type, pem in ((0, CA_CERT), (1, CLIENT_CERT), (2, CLIENT_KEY)):
        if pem:
            await at(f'AT%CMNG=0,{SEC_TAG},{cert_type},"{pem}"', timeout=5000)

    await at(f"AT%CMNG=1,{SEC_TAG}")  # Must list every type written above
    await at("AT+CFUN=0", timeout=5000)  # Saves the XEPCO setting in the modem

    # Connection test
    await at("AT+CFUN=1")
    await nb.wait_for_network_connection(timeout=120000)
    await at(f'AT#XMQTTCFG="{MQTT_CLIENT_ID}",300,1')
    r = await at(f'AT#XMQTTCON=1,"{MQTT_USER}","{MQTT_PASSWD}","{MQTT_HOST}",{MQTT_PORT},{SEC_TAG}', "#XMQTTEVT: 0,0", 30000)
    print("TLS CONNECTION:", "OK" if r else "FAILED")

asyncio.new_event_loop()  # Drops the main.py tasks left pending by Ctrl-C
asyncio.run(main())
