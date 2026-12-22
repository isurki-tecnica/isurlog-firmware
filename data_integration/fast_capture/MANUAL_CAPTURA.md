# Manual: modo de captura rápida (1 Hz)

Este modo es experimental: está en la rama `captura-1hz` y no forma parte de las versiones publicadas.

## 1. Qué hace

Normalmente el ISURLOG lee sus sensores cada `latency_time`, envía los datos y vuelve a deep sleep. Con el modo de captura, un comando MQTT pone el equipo a **leer el Modbus cada segundo** durante el tiempo que se indique (por defecto 48 h).

- **Se guarda todo en la flash.** Cada muestra se escribe en la memoria interna del equipo, haya cobertura o no.
- **Envío casi en tiempo real.** Cada 30 s sale un mensaje con las 30 muestras nuevas al topic normal de datos, en formato IsurlogLPP.
- **Recuperar lo que falte.** Si un mensaje se pierde, los datos siguen en flash y se pueden volver a pedir con `CAPTURE UPLOAD`.
- **Valor convertido.** El valor es el mismo que en la telemetría normal: se aplican decimales, offset, invert, coma flotante y orden de bytes de la configuración.

Requisitos:

- **Equipo NB-IoT/LTE-M con alimentación externa.** Durante la captura el equipo no duerme.
- **Entre 1 y 4 canales Modbus habilitados** en `dynamic_config`. Se capturan todos los habilitados; lo normal es uno.

## 2. Ciclo de vida

```
idle --START--> active --(fin de tiempo / STOP / memoria llena)--> done | stopped | full
                                                                        |
                                              (UPLOAD si faltan datos)  |
                                                                        v
idle <-------------------------------- DELETE --------------------------+
```

- Solo puede haber **una captura en el equipo**. Para empezar otra hay que borrar la anterior con `CAPTURE DELETE`. El equipo nunca borra nada por su cuenta.
- **Estados:**
  - `idle`: sin captura;
  - `active`: capturando;
  - `done`: terminó por tiempo;
  - `stopped`: parada con STOP;
  - `full`: memoria llena;
  - `error`: error interno (el motivo queda en el log).

## 3. Comandos

Se envían como texto al topic de downlink del equipo: `<base_topic>/config/<serie>`, por ejemplo `isurlog/config/c-XXXX`. Las respuestas llegan a `<base_topic>/capture_ack/<serie>`.

| Comando | Qué hace | Respuesta |
|---|---|---|
| `CAPTURE START [duracion_s] [periodo_s]` | Empieza a capturar. Por defecto 172800 s (48 h) y 1 s. | `START OK id=<id> ch=<canales> rec=<bytes/muestra> end=<unix fin> max_h=<horas que caben>` |
| `CAPTURE STOP` | Termina la captura antes de tiempo. | `STOP OK id=<id> records=<n>` |
| `CAPTURE STATUS` | Informa del estado. | `STATUS state=... id=... records=... unsent=... misses=... misses_read=... misses_late=... misses_full=... free_kb=... left_h=... max_read_ms=... max_write_ms=...` |
| `CAPTURE UPLOAD` | Reenvía **toda** la captura. | `UPLOAD OK from=<t> to=<t> records=<n>` y, al acabar, `UPLOAD DONE records=<n>` |
| `CAPTURE UPLOAD <t_desde> [t_hasta]` | Reenvía las muestras entre esos dos instantes (tiempo unix, ambos incluidos). Sin `t_hasta`, hasta el final. | Igual que el anterior |
| `CAPTURE DELETE` | Borra la captura de la flash y vuelve a `idle`. | `DELETE OK` |

**Mensajes que el equipo envía por su cuenta** a `capture_ack`:

- `CAPTURE END state=<done|stopped|full|error> id=<id> records=<n> misses=<n> misses_read=<n> misses_late=<n> misses_full=<n>`, al terminar.
- `CAPTURE FULL id=<id> records=<n>`, si se llena la memoria.
- `UPLOAD DONE records=<n>`, al terminar un reenvío.

**Errores posibles:**

- **START:**
  - `capture already active`: ya hay una captura en marcha.
  - `previous capture not deleted`: queda una captura anterior. Hay que enviar `CAPTURE DELETE`.
  - `no modbus channels enabled`: no hay ningún canal Modbus habilitado.
  - `too many modbus channels`: hay más de 4.
  - `modem is not nb-iot`: el equipo no es NB-IoT.
  - `invalid parameters`: duración o periodo no válidos.
  - `not enough free space`: no cabe ni 1 h de captura.
- **STOP:** `no active capture`.
- **UPLOAD:** `no capture file`.
- **DELETE:**
  - `capture active`: hay que parar la captura antes;
  - `upload in progress`: hay que esperar a `UPLOAD DONE`.
- **Comando mal escrito:** `ERROR unknown command`. Va en mayúsculas: `CAPTURE START`, no `capture start`.

**Cuánto tarda en llegar un comando:**

- **Con el equipo en deep sleep,** lo despierta el módem al recibirlo. Puede tardar de segundos a unos minutos, según el ciclo eDRX de la red.
- **Con la captura activa,** se atiende en 30 s como mucho.

## 4. Detalles de funcionamiento

### Datos

- **Topic:** cada mensaje va a `<base_topic>/datos/<serie>`, el mismo que la telemetría normal.
- **Formato:** cada muestra es `addUnixTime` + `addModbusInput` (o `addModbusGenericInput` si es fc 1/2 o `long_int`).
- **Rango de `addModbusInput`:** de −327,67 a 327,67, con 2 decimales, igual que en la telemetría normal. Una lectura fuera de rango o fallida no se guarda y cuenta como `misses`.

### Muestras perdidas (`misses`)

`misses` cuenta las muestras que **el equipo no llegó a guardar**. No se pueden recuperar con `UPLOAD`. Una muestra guardada que se pierde por el camino no es un miss: sale en `gaps` y se recupera con `upload`.

| Campo | Qué cuenta | Dónde mirar |
|---|---|---|
| `misses_read` | Lectura Modbus fallida (sin respuesta, timeout, CRC) o valor fuera de rango | Log: `Failed Modbus read on channel X` o `out of the ... range` |
| `misses_late` | Segundos perdidos porque el equipo estuvo ocupado más de un periodo | Log: `sample slot(s) lost`; `max_read_ms` y `max_write_ms` en `STATUS` |
| `misses_full` | Muestras descartadas porque se llenó la memoria | Estado `full` |

`misses` es la suma de los tres. Los mensajes del log salen como mucho una vez por minuto, pero el contador lleva la cuenta exacta.

`max_write_ms` es la escritura a flash más lenta (cada 30 muestras). Si una tarda más de 500 ms, el log lo indica, separando el tiempo de consultar el espacio libre, el de escribir los datos y el de guardar `state.json`.
- **Tamaño de los mensajes:**
  - en el ritmo normal, 30 muestras cada 30 s;
  - al recuperar atrasos, hasta 50 muestras por mensaje y 5 mensajes cada 30 s.

  Recuperar 48 h completas tardaría unas 6 h.

### Hora

- **Origen:** el timestamp sale del RTC del equipo y se recalibra cada 10 min.
- **Huecos:** una lectura perdida deja un hueco; nunca se repite un timestamp.

### Memoria

- **Espacio:** hay unos 4 MB libres y se reservan 200 KB para la configuración y los logs.
- **Duración máxima:** con 1 canal a 1 Hz caben unas 108 h, y 48 h ocupan ~1,7 MB. Cada muestra ocupa 6 + 4 × nº de canales bytes.
- **Memoria llena:** la captura se para y el estado pasa a `full`.

### Durante la captura

- **Alimentación:** VDC, 5V y, si `active_vdc` está activo, la salida digital se quedan encendidos todo el tiempo.
- **Telemetría normal:** sigue saliendo cada `latency_time` (batería, temperatura y humedad internas, señal, etc.), pero **sin el canal Modbus**, que solo llega por la captura.
- **Isurnode:** no se lee.
- **Comandos `SD`/`EV`:** se siguen aceptando, pero conviene **no enviarlos** con una captura en marcha.
  - `SD OFF` puede apagar el sensor si se alimenta desde la salida `active_vdc`.
  - Los comandos `EV` reconfiguran el puerto RS485 que usa la captura.

### Reset y deep sleep

- **Tras un reset o corte de alimentación:** la captura continúa sola al arrancar, sobre el mismo fichero. Queda un hueco del tiempo que estuvo parado.
  - El estado (`state.json`) se guarda cada 5 min durante la captura, no en cada escritura, para no frenar el muestreo. El número de muestras sale del tamaño del fichero, así que no se pierde. Lo único que puede retroceder hasta 5 min es la marca de lo ya enviado, y esas muestras se vuelven a mandar (mismo timestamp, se sobrescriben en InfluxDB). Los contadores de `misses` también pueden quedarse cortos en lo que pasó en esos últimos minutos.
- **Módem durante la captura:** se queda despierto entre envíos, en vez de dormirlo y despertarlo cada 30 s. Se duerme cuando ya no queda nada por enviar, o antes de que el equipo entre en deep sleep. Los comandos que llegan entre dos envíos esperan en el buffer y se atienden en el siguiente (30 s como mucho).
- **Cuándo no duerme el equipo:**
  - durante la captura;
  - después de ella, mientras queden datos por enviar o un `UPLOAD` en curso.
- **Límite de seguridad:** si en 6 h no consigue enviar nada (por ejemplo, sin red), vuelve al deep sleep normal. Los datos siguen en flash y se pueden pedir después con `CAPTURE UPLOAD`.

## 5. Instalación

### En el equipo

1. Compila e instala el firmware de esta rama: `src/modules` va congelado dentro de él, así que copiar solo los `.py` no basta.
2. Copia `app/main.py` a `/main.py`.

La configuración del equipo no cambia.

**No copies al equipo** lo que hay en `data_integration/fast_capture`: es para el PC y el servidor.

### En el servidor

- Hay que copiar `decode_payload_v10.py` junto a `IsurlogLPP.py` (en `data_integration`) y apuntar a él el `command` de `[[processors.execd]]` en el `.conf` de Telegraf.
- **Con un script que guarde un solo punto por mensaje** (como `decode_payload_v9.py`), InfluxDB solo guarda 1 de cada 30 muestras**: la última de cada mensaje.
- Para payloads normales, v10 produce exactamente lo mismo que v9.

## 6. Programa de prueba en el PC: `capture.py`

`data_integration/fast_capture/capture.py` se ejecuta en el PC y hace tres cosas:

- envía los comandos;
- muestra las respuestas y los datos decodificados (con el `IsurlogLPP.py` de `data_integration`);
- guarda cada muestra en un CSV y detecta los huecos.

### 6.1 Preparar el entorno virtual (solo la primera vez)

En PowerShell:

```powershell
cd <carpeta_del_repositorio>\data_integration\fast_capture
```

```powershell
py -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
python -m pip install -r requirements.txt
```

Con el entorno activado, el prompt empieza por `(.venv)`.

**Si `Activate.ps1` da un error de "ejecución de scripts deshabilitada",** tienes dos opciones:

- **Permitir scripts solo en esa ventana** (no cambia nada permanente):
  ```powershell
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
  ```
- **No activar el entorno** y llamar a su Python directamente:
  ```powershell
  .\.venv\Scripts\python.exe capture.py --host <ip_del_servidor> --serial c-XXXX --user <usuario>
  ```

El entorno también se puede crear fuera del repositorio, por ejemplo con `py -m venv C:\venvs\captura`, y activarlo con `C:\venvs\captura\Scripts\Activate.ps1`.

### 6.2 Ejecutar (cada vez)

```powershell
cd <carpeta_del_repositorio>\data_integration\fast_capture
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
python capture.py --host <ip_del_servidor> --serial c-XXXX --user <usuario>
```

- **Contraseña:** el programa pide la contraseña MQTT. Escríbela y pulsa Enter; no se ve nada mientras escribes, es normal.
- **Al conectar** aparece `Conectado. Escuchando ...` y el prompt `>`.
- **Para salir:** `quit` o Ctrl+C.
- **Para desactivar el entorno:** `deactivate`.

**Usuario y contraseña** son los del broker MQTT. Valen los mismos que usan los equipos, que están en `dynamic_config` → `communications` → `mqtt` (`user`, `passwd`). Para no escribirlos cada vez, se pueden dejar en la ventana de PowerShell:

```powershell
$env:ISURLOG_MQTT_USER = "<usuario>"
```

```powershell
$env:ISURLOG_MQTT_PASS = "<contraseña>"
```

### 6.3 Opciones

| Opción | Por defecto | Para qué |
|---|---|---|
| `--host` | (obligatoria) | IP o nombre del broker MQTT |
| `--serial` | (obligatoria) | Número de serie del equipo, por ejemplo `c-XXXX` |
| `--user` / `--password` | variables `ISURLOG_MQTT_USER` / `ISURLOG_MQTT_PASS` | Credenciales MQTT. Sin `--password`, se piden por teclado. |
| `--base-topic` | `isurlog` | El `base_topic` del equipo |
| `--port` | 1883 (8883 con `--tls`) | Puerto del broker |
| `--tls` / `--cafile` | no | Conexión cifrada |
| `--period` | 1 | Periodo de captura en s, para detectar huecos. `start` lo actualiza solo. |
| `--csv` | `capture_<serie>_<fecha>.csv` | Fichero donde se guardan las muestras |
| `--lpp-dir` | la carpeta de `capture.py`; si ahí no está, `data_integration` | Carpeta con `IsurlogLPP.py` |

### 6.4 Comandos dentro del programa

| Escribes | Qué hace |
|---|---|
| `start 600` | Envía `CAPTURE START 600` (10 min) |
| `start 600 2` | Envía `CAPTURE START 600 2` (10 min, una muestra cada 2 s) |
| `stop` / `status` / `delete` | Envía `CAPTURE STOP` / `STATUS` / `DELETE` |
| `upload` | Envía `CAPTURE UPLOAD` (todo) |
| `upload <t_desde> <t_hasta>` | Envía `CAPTURE UPLOAD` de ese rango |
| `gaps` | Lista los huecos detectados con el `upload` exacto para pedir cada uno (de uno en uno: un UPLOAD nuevo sustituye al pendiente) |
| `stats` | Resumen: mensajes recibidos, muestras únicas y repetidas, % completo y ruta del CSV |
| `raw <texto>` | Envía el texto tal cual, por ejemplo `raw Wake` |
| `CAPTURE ...` | Lo envía tal cual |
| `help` / `quit` | Ayuda / salir |

**Lo que se ve en pantalla:**

```
[12:01:05] ACK  START OK id=1796000000 ch=0 rec=10 end=1796000600 max_h=108
[12:01:36] CAPTURA 30 muestras (30 nuevas) 2026-12-07 11:01:05 UTC -> 30s | ultima: ch0=12.63 | total 30
[12:10:00] TELEMETRIA NORMAL: VoltageInput0=3700.0, TemperatureSensor1=21.5, ModemData0=58.0
```

**Columnas del CSV:** `recibido_local`, `ts_unix`, `ts_utc`, `canal`, `tipo`, `valor` y `duplicado` (1 si esa muestra ya había llegado antes, por ejemplo por un `UPLOAD`).

## 7. Prueba recomendada (10 minutos)

1. Comprueba que el equipo tiene el canal Modbus habilitado y arranca `capture.py`.
2. Envía `status`. Debe responder `STATUS state=idle ...`.
3. Envía `start 600`. Debe llegar `START OK ...` y, desde ahí, un mensaje `CAPTURA 30 muestras` cada ~30 s.
4. Envía `status` durante la captura. `misses` debería quedarse en 0 o casi, y tanto `max_read_ms` como `max_write_ms` muy por debajo de 1000.
5. Resetea el equipo a mitad. La captura debe continuar; después `gaps` mostrará el hueco.
6. Pide ese hueco con el `upload` que sugiere `gaps`. Llegará `UPLOAD DONE`, aunque el hueco del reset no tiene datos.
7. Espera a `CAPTURE END state=done ...`, o envía `stop`.
8. Envía `upload`. Llega todo otra vez, marcado como repetido, y `stats` debe dar 100 % menos el hueco del reset.
9. Envía `delete`. Debe responder `DELETE OK` y el equipo vuelve al deep sleep normal.

## 8. Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| `No se puede conectar ... getaddrinfo failed` | IP mal escrita en `--host` |
| `Conexion rechazada por el broker` | Usuario o contraseña incorrectos |
| Conecta pero no llega nada | `--serial` o `--base-topic` no coinciden con el equipo |
| El comando tarda minutos en responder | El equipo estaba en deep sleep; espera al ciclo eDRX |
| `START ERROR previous capture not deleted` | Hay una captura anterior: `delete` (y antes `upload` si se necesitan sus datos) |
| Llegan mensajes de captura, pero en InfluxDB solo hay 1 de cada 30 puntos | El servidor sigue con `decode_payload_v9.py`; hay que desplegar el v10 |
| `misses_read` crece | Falla la lectura Modbus o el valor está fuera de ±327,67; mira el log del equipo |
| `misses_late` crece | El equipo se bloquea más de 1 s; mira `max_read_ms`, `max_write_ms` y los avisos `flash write took` del log |
