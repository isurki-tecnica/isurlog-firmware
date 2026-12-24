# Seguridad

Cómo está protegido el ISURLOG, cómo configurarlo y usarlo de forma segura, cómo se distribuyen las actualizaciones de seguridad y cómo notificar una vulnerabilidad. Para el aprovisionamiento en fábrica de PINs y certificados (desarrolladores e integradores), ver [3.1. Aprovisionamiento de Seguridad en Fábrica](security-provisioning.md). Para la información normativa, ver [Conformidad Normativa](regulatory-compliance.md).

El ISURLOG está diseñado para cumplir los requisitos de ciberseguridad de la Directiva de equipos radioeléctricos (Reglamento Delegado (UE) 2022/30, normas EN 18031-1 y EN 18031-2), e Isurki lo está preparando para el Reglamento de Ciberresiliencia (Reglamento (UE) 2024/2847, CRA).

## Funciones de Seguridad

| | |
| :--- | :--- |
| **MQTT (Wi-Fi y NB-IoT)** | Sobre TLS (puerto 8883) en la configuración por defecto, verificando el certificado y el nombre del broker (firmware v2.0.8 o posterior). Si la conexión TLS falla, el equipo no recurre a una sin cifrar. Los equipos NB-IoT/LTE-M sin `sec_tag` configurado, como los actualizados desde versiones anteriores, conectan sin TLS |
| **LoRaWAN** | Activación OTAA con una AppKey única por equipo; cifrado AES-128 e integridad de mensajes de LoRaWAN |
| **Consola serie (UART)** | Protegida con el PIN del equipo. Tras 3 intentos fallidos el equipo se bloquea y se reinicia |
| **Bluetooth (BLE)** | Desactivado por defecto: se activa bajo demanda con el imán (ver [5. Funcionamiento del Datalogger](datalogger-operation.md)). Emparejamiento protegido con el PIN del equipo; si no hay PIN configurado, el BLE no se inicia |
| **PIN del equipo** | Único para cada equipo, cargado en fábrica. No existen PINs por defecto ni compartidos |
| **REPL remoto** | Solo para usuarios de IsurDASH que tienen el equipo en su cuenta; nunca disponible por Bluetooth (ver [6.9. Mantenimiento de Dispositivos](isurdash-maintenance.md)) |
| **Cuentas de IsurDASH** | Solo por invitación, con una contraseña personal elegida por cada usuario (ver [6.1. Acceso e Inicio de Sesión](isurdash-access-login.md)) |
| **Actualizaciones de firmware** | Solo versiones oficiales, descargadas de la [página de Releases de GitHub](https://github.com/isurki-tecnica/isurlog-firmware/releases); cada imagen se comprueba (SHA-256) antes de instalarla |
| **Código abierto** | El código fuente del firmware es público (GPL-3.0) y cualquiera puede auditarlo |

## Configuración y Uso Seguros

* **Mantener el firmware actualizado:** instalar la versión marcada como **Latest** (ver [Actualizaciones de Seguridad](#actualizaciones-de-seguridad)).
* **Mantener el PIN del equipo en secreto.** Cualquiera que tenga el PIN y acceso físico al equipo puede abrir la consola serie o emparejarse por BLE. Si el PIN puede haberse divulgado, contactar con tecnica@isurki.com.
* **Restringir el acceso físico:** instalar el ISURLOG donde personas no autorizadas no puedan abrir la caja. Activar la alarma de vandalismo (acelerómetro) para recibir un aviso si el equipo se mueve o se manipula (ver [1.8. Sensores Internos y Diagnóstico](sensor-connections.md#18-sensores-internos-y-diagnostico)).
* **Broker MQTT propio:** si el equipo envía los datos a un broker propio, usar un certificado del broker emitido para su nombre de host y aprovisionar la CA como se describe en [3.1. Aprovisionamiento de Seguridad en Fábrica](security-provisioning.md).
* **Gestionar los usuarios de IsurDASH:** dar a cada persona su propia cuenta y eliminar las de quienes ya no necesiten acceso (ver [6.6. Usuarios](isurdash-users.md)).

### Retirada y Cesión del Equipo

Antes de entregar un ISURLOG a un tercero, enviarlo a reparar o desecharlo, restaurar su configuración de fábrica con **Reset de fábrica** en IsurDASH (ver [6.9. Mantenimiento de Dispositivos](isurdash-maintenance.md)) y quitarlo de la cuenta de IsurDASH. Para el desecho, ver [Conformidad Normativa](regulatory-compliance.md#desecho-y-reciclaje).

## Actualizaciones de Seguridad

* Las correcciones de seguridad se publican como nuevas versiones de firmware en la [página de Releases de GitHub](https://github.com/isurki-tecnica/isurlog-firmware/releases), con sus cambios descritos en las notas de la versión y en la pestaña **Novedades Isurlog** de IsurDASH (ver [6.2. Dashboard](isurdash-dashboard.md)).
* Las actualizaciones son gratuitas y no requieren ninguna suscripción. Se instalan de forma remota (**Remoto**) o por el puerto serie desde IsurDASH (ver [6.9. Mantenimiento de Dispositivos](isurdash-maintenance.md#actualizacion-de-firmware)).
* **Periodo de soporte:** Isurki proporciona actualizaciones de seguridad para cada ISURLOG durante al menos **5 años** desde su puesta en el mercado.

!!! warning "Actualizar equipos desde versiones anteriores a la 2.0.8"
    Los equipos NB-IoT/LTE-M actualizados desde una versión anterior siguen conectando sin TLS hasta que se guardan los certificados en el módem y se configuran el nombre de host del broker (en lugar de su dirección IP), `sec_tag` y el puerto 8883 — ver [3.1.2 MQTT por NB-IoT/LTE-M](security-provisioning.md#312-mqtt-por-nb-iotlte-m-nrf9151).

## Notificar una Vulnerabilidad

Si se cree haber encontrado una vulnerabilidad de seguridad en el ISURLOG, su firmware o IsurDASH, se ruega notificarla de forma privada por correo electrónico a **tecnica@isurki.com**, con el asunto **SECURITY**. No abrir una incidencia pública en GitHub.

Incluir, en la medida de lo posible:

* El modelo afectado (Isurlog, Isurlog-NB o Isurlog-LR) y la versión de firmware.
* Una descripción de la vulnerabilidad y de su posible impacto.
* Los pasos para reproducirla, o una prueba de concepto.
* Un medio de contacto.

Qué hace Isurki con la notificación:

1. Confirma la recepción en un plazo de **5 días laborables**.
2. Evalúa la notificación e informa de los avances.
3. Publica una corrección lo antes posible y la anuncia en las notas de la versión, con mención a quien la notificó si así lo desea.

Se ruega dar a Isurki un plazo razonable para publicar la corrección antes de divulgar la vulnerabilidad públicamente.

## Avisos de Seguridad

Vulnerabilidades corregidas en versiones publicadas:

| Firmware | Problemas corregidos |
| :--- | :--- |
| **v2.0.8** | MQTT por NB-IoT/LTE-M admite ahora TLS con verificación del servidor, activado en la configuración por defecto (antes sin cifrar, puerto 1883). MQTT por Wi-Fi verifica ahora el certificado del broker. La consola serie ya no permite el acceso cuando no hay PIN configurado. Se ha eliminado el PIN de BLE por defecto |
