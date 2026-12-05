# 3.1. Aprovisionamiento de Seguridad en Fábrica

A partir del firmware **2.0.8**, el ISURLOG falla de forma segura: MQTT solo se usa sobre TLS verificando el certificado del broker, y no existe un PIN por defecto para la consola serie ni para BLE. Por ello, cada equipo necesita que se carguen en fábrica los elementos siguientes, **antes** de salir de producción. Un equipo al que le falte alguno no conectará (MQTT), no se anunciará (BLE) o rechazará la consola (UART).

| Elemento | Dónde | Necesario para |
|---|---|---|
| PIN propio de cada equipo | `config/static_config.json` → `"pin"` | Consola UART, emparejamiento BLE |
| Certificado de la CA del broker (PEM) | Módem nRF9151, `sec_tag` 1001 (`AT%CMNG`) | MQTT por NB-IoT/LTE-M |
| Certificado de la CA del broker (DER) | Flash del ESP32, `config/mqtt_ca.der` | MQTT por Wi-Fi |

## 3.1.1 PIN propio de cada equipo

Se debe fijar un `"pin"` único de 6 dígitos en `config/static_config.json` antes de cargar la carpeta `/app` ([3. Grabado del Firmware y Carga de la Aplicación](flashing-application-upload.md)). El PIN no puede ser un valor compartido entre equipos (no se debe usar el ejemplo `123456` del repositorio).

* **Consola serie:** en un equipo en blanco (todavía sin `config/static_config.json` en el sistema de ficheros) la consola queda abierta para poder cargar la aplicación y la configuración. En cuanto existe `config/static_config.json`, la consola pide el PIN; si el fichero no tiene PIN (o no se puede leer) el acceso se **deniega** y el equipo se reinicia. La configuración con el PIN correcto debe cargarse en la misma sesión.
* **BLE:** si no hay PIN configurado, el modo BLE no se inicia (ni anuncio ni emparejamiento).

## 3.1.2 MQTT por NB-IoT/LTE-M (nRF9151)

El firmware envía `AT#XMQTTCON=1,"<user>","<passwd>","<url>",<port>,<sec_tag>`. Con un `sec_tag`, el Serial LTE Modem conecta por TLS con `TLS_PEER_VERIFY_REQUIRED` y comprueba el nombre del broker contra su certificado.

* `communications.mqtt.port`: por defecto **8883**.
* `communications.mqtt.sec_tag`: por defecto **1001** (se usa si falta la clave).
* `communications.mqtt.ip`: debe ser el **nombre de host** del broker que figura en su certificado (no una IP, salvo que el certificado la incluya).

El certificado de la CA que firmó el certificado del broker se guarda en el módem bajo ese `sec_tag`. Las credenciales solo pueden escribirse con el módem desconectado de la red:

```
AT+CFUN=4
AT%CMNG=0,1001,0,"-----BEGIN CERTIFICATE-----
MIID...
-----END CERTIFICATE-----"
AT%CMNG=1,1001
AT+CFUN=0
```

* `AT%CMNG=0,<sec_tag>,0,"<PEM>"`: escribe (opcode 0) un certificado de CA raíz (tipo 0).
* `AT%CMNG=1,1001` lista lo guardado bajo ese tag, para comprobarlo.

Los comandos pueden enviarse a través de la consola del ESP32 (con el módem habilitado) o directamente al nRF9151 con el gestor de certificados de *Cellular Monitor* en nRF Connect for Desktop. El certificado queda en la memoria no volátil del módem; solo hay que volver a escribirlo si cambia la CA del broker.

!!! warning "Equipos ya instalados"
    Los equipos NB-IoT/LTE-M actualizados desde una versión anterior conservan `"port": 1883` en su `dynamic_config.json`. Hay que cambiar el puerto a 8883 (downlink `setMQTTPort`) y aprovisionar la CA antes o junto con la actualización; de lo contrario no volverán a conectar.

## 3.1.3 MQTT por Wi-Fi (ESP32)

El cliente MQTT por Wi-Fi usa siempre TLS (puerto 8883), verifica el certificado del broker (`CERT_REQUIRED`) y comprueba el nombre de host (`communications.mqtt.ip`).

El certificado de la CA del broker se guarda en formato DER en `config/mqtt_ca.der` (se puede indicar otra ruta con `communications.mqtt.ca_file`):

```
openssl x509 -in ca.pem -outform der -out mqtt_ca.der
```

y se carga junto con el resto de ficheros de `/app/config`. Si falta el fichero, el equipo registra un error y no conecta (nunca recurre a una conexión sin verificar).

!!! note
    La validación del certificado puede depender del reloj del equipo (fechas de validez del certificado). Conviene asegurarse de que el RTC está en hora (NTP/hora de red) antes de la primera conexión.
