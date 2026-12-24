# 3.1. Aprovisionamiento de Seguridad en Fábrica

A partir del firmware **2.0.8**, la configuración por defecto usa MQTT sobre TLS verificando el certificado del broker, y no existe un PIN por defecto para la consola serie ni para BLE. Por ello, cada equipo nuevo necesita que se carguen en fábrica los elementos siguientes, **antes** de salir de producción. Un equipo al que le falte alguno no conectará (MQTT), no se anunciará (BLE) o rechazará la consola (UART).

| Elemento | Dónde | Necesario para |
|---|---|---|
| PIN propio de cada equipo | `config/static_config.json` → `"pin"` | Consola UART, emparejamiento BLE |
| Certificado de la CA del broker (PEM) | Módem nRF9151, `sec_tag` 1001 (`AT%CMNG`) | MQTT por NB-IoT/LTE-M |
| Certificado de cliente y clave privada (PEM), propios de cada equipo | Módem nRF9151, mismo `sec_tag` | MQTT por NB-IoT/LTE-M, solo si el broker exige certificado de cliente |
| Certificado de la CA del broker (DER) | Flash del ESP32, `config/mqtt_ca.der` | MQTT por Wi-Fi |

## 3.1.1 PIN propio de cada equipo

Se debe fijar un `"pin"` único de 6 dígitos en `config/static_config.json` antes de cargar la carpeta `/app` ([3. Grabado del Firmware y Carga de la Aplicación](flashing-application-upload.md)). El PIN no puede ser un valor compartido entre equipos (la plantilla del repositorio no trae ninguno: `"pin": null`).

* **Consola serie:** en un equipo en blanco (todavía sin `config/static_config.json` en el sistema de ficheros) la consola queda abierta para poder cargar la aplicación y la configuración. En cuanto existe `config/static_config.json`, la consola pide el PIN; si el fichero no tiene PIN (o no se puede leer) el acceso se **deniega** y el equipo se reinicia. La configuración con el PIN correcto debe cargarse en la misma sesión.
* **BLE:** si no hay PIN configurado, el modo BLE no se inicia (ni anuncio ni emparejamiento).

## 3.1.2 MQTT por NB-IoT/LTE-M (nRF9151)

Se usa TLS cuando `sec_tag` está configurado **y** el puerto es 8883. En ese caso el firmware envía `AT#XMQTTCON=1,"<user>","<passwd>","<url>",<port>,<sec_tag>`, y el Serial LTE Modem conecta por TLS con `TLS_PEER_VERIFY_REQUIRED` y comprueba el nombre del broker contra su certificado.

* `communications.mqtt.port`: **8883** en la configuración por defecto.
* `communications.mqtt.sec_tag`: **1001** en la configuración por defecto. Sin esta clave, o con otro puerto, el equipo conecta **sin TLS** y lo avisa en el log.
* `communications.mqtt.ip`: debe ser el **nombre de host** del broker que figura en su certificado (no su dirección IP). De lo contrario, el módem rechaza el certificado del broker.

En el módem se guardan bajo ese `sec_tag`:

* El **certificado de la CA** que firmó el certificado del broker. Siempre es necesario.
* El **certificado de cliente y su clave privada**, solo si el broker exige certificado de cliente (en Mosquitto, `require_certificate true`). Deben ser propios de cada equipo y estar firmados por una CA en la que confíe el broker.

El programa [`tools/load_certificate.py`](https://github.com/isurki-tecnica/isurlog-firmware/blob/main/tools/load_certificate.py) los guarda y prueba la conexión. Se detiene `main.py` con Ctrl-C, se rellenan los valores del principio del programa y se ejecuta en el equipo desde el editor (por ejemplo, Thonny).

!!! danger "Clave privada"
    Una vez rellenado, el programa contiene la clave privada del equipo y la contraseña MQTT. No debe subirse a ningún repositorio ni dejarse guardado en el equipo.

Estos son los comandos que envía al módem. Las credenciales solo pueden escribirse con el módem desconectado de la red:

```
AT+CFUN=4
AT%CMNG=0,1001,0,"-----BEGIN CERTIFICATE-----
MIID...
-----END CERTIFICATE-----"
AT%CMNG=0,1001,1,"<certificado de cliente>"
AT%CMNG=0,1001,2,"<clave privada de cliente>"
AT%CMNG=1,1001
AT+CFUN=0
```

* `AT%CMNG=0,<sec_tag>,<tipo>,"<PEM>"`: escribe (opcode 0) una credencial. Tipos: 0 = certificado de la CA, 1 = certificado de cliente, 2 = clave privada de cliente.
* `AT%CMNG=1,1001` lista lo guardado bajo ese tag, para comprobarlo.

Las credenciales también pueden escribirse directamente en el nRF9151 con el gestor de certificados de *Cellular Monitor* en nRF Connect for Desktop. Quedan en la memoria no volátil del módem; solo hay que volver a escribirlas si cambian.

!!! warning "Equipos ya instalados"
    Los equipos NB-IoT/LTE-M actualizados desde una versión anterior no tienen `sec_tag` en su `dynamic_config.json`, así que siguen conectando sin TLS. Para pasar uno a TLS, primero se guardan los certificados en el módem y después se configuran a la vez el nombre de host del broker en `ip` (en lugar de su dirección IP), `sec_tag` y el puerto 8883. Si solo se cambia alguno de ellos, el equipo no conectará.

## 3.1.3 MQTT por Wi-Fi (ESP32)

El cliente MQTT por Wi-Fi usa siempre TLS (puerto 8883), verifica el certificado del broker (`CERT_REQUIRED`) y comprueba el nombre de host (`communications.mqtt.ip`).

El certificado de la CA del broker se guarda en formato DER en `config/mqtt_ca.der` (se puede indicar otra ruta con `communications.mqtt.ca_file`):

```
openssl x509 -in ca.pem -outform der -out mqtt_ca.der
```

y se carga junto con el resto de ficheros de `/app/config`. Si falta el fichero, el equipo registra un error y no conecta (nunca recurre a una conexión sin verificar).

!!! warning "Certificados de cliente"
    El cliente Wi-Fi no admite certificados de cliente, por lo que no puede conectar con un broker que los exija.

!!! note
    La validación del certificado puede depender del reloj del equipo (fechas de validez del certificado). Conviene asegurarse de que el RTC está en hora (NTP/hora de red) antes de la primera conexión.
