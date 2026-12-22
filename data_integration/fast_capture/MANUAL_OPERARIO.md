# ISURLOG: captura rápida. Guía rápida del operario

Con el programa `capture.py` le dices a un datalogger ISURLOG que empiece a medir **cada segundo**, ves los datos según llegan y los guardas en un fichero CSV que se abre con Excel.

## 1. Lo que necesitas

- Un PC con Windows y conexión a Internet.
- La carpeta `captura` con estos 3 ficheros:
  - `capture.py`
  - `IsurlogLPP.py`
  - `requirements.txt`
- Estos datos, que te da ISURKI:
  - **dirección del servidor**;
  - **usuario y contraseña**;
  - **número de serie** del datalogger, por ejemplo `c-XXXX`, en la etiqueta del equipo.

## 2. Instalación (solo la primera vez)

### 2.1 Instalar Python

1. Descarga Python 3 desde <https://www.python.org/downloads/>, la versión 3.10 o más nueva.
2. Al instalar, **marca la casilla "Add python.exe to PATH"**.
3. Para comprobarlo, abre **PowerShell** (menú Inicio → escribe `PowerShell`) y escribe:
   ```powershell
   py --version
   ```
   Debe salir algo como `Python 3.13.x`.

### 2.2 Preparar el programa

En PowerShell, ve a la carpeta `captura`. Cambia la ruta por la tuya:

```powershell
cd C:\captura
```

Crea el entorno del programa:

```powershell
py -m venv .venv
```

Instala lo que necesita:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Listo. No hay que repetirlo.

## 3. Arrancar el programa (cada vez)

Abre PowerShell y escribe:

```powershell
cd C:\captura
```

```powershell
.\.venv\Scripts\python.exe capture.py --host <ip_del_servidor> --serial c-XXXX --user <usuario>
```

Cambia la dirección del servidor, el número de serie y el usuario por los tuyos.

1. Te pedirá la **contraseña**. Escríbela y pulsa Enter. **No se ve nada mientras escribes; es normal.**
2. Si todo va bien, sale `Conectado...` y el símbolo `>`. Ahí se escriben los comandos.

## 4. Comandos

Escribe el comando detrás de `>` y pulsa Enter.

| Comando | Para qué |
|---|---|
| `status` | Ver cómo está el equipo |
| `start` | Empezar a capturar durante **48 horas** (lo normal) |
| `start 600` | Capturar solo **600 segundos** (10 min), para probar |
| `stop` | Parar la captura antes de tiempo |
| `gaps` | Ver si faltan datos. Si faltan, te dice qué comando `upload ...` escribir |
| `upload` | Pedir al equipo que vuelva a enviar **todos** los datos |
| `upload <desde> <hasta>` | Pedir solo un trozo; copia la línea que te da `gaps` |
| `stats` | Resumen: cuántos datos han llegado y dónde está el fichero CSV |
| `delete` | **Borrar** la captura del equipo. Hazlo solo cuando ya tengas todos los datos |
| `quit` | Salir del programa |

**El equipo responde** con líneas que empiezan por `ACK`, por ejemplo `ACK START OK ...`. **Los datos** aparecen como `CAPTURA 30 muestras ...` más o menos cada 30 segundos.

**La primera respuesta puede tardar unos minutos:** el equipo está dormido y tarda en despertar. Una vez capturando, responde en menos de 30 segundos.

## 5. Una captura paso a paso

1. Arranca el programa (apartado 3).
2. Escribe `status`. Debe responder `ACK STATUS state=idle ...`.
3. Escribe `start`. Debe responder `ACK START OK ...`. A partir de ahí llegan datos cada ~30 s.
4. Deja el programa abierto. Puedes escribir `status` cuando quieras para ver cómo va.
5. A las 48 h llega `ACK CAPTURE END ...`. Para acabar antes, escribe `stop`.
6. Escribe `gaps`:
   - si dice **"Sin huecos"**, ya tienes todo;
   - si hay huecos, escribe el `upload ...` que te indica, **uno cada vez**, esperando a `ACK UPLOAD DONE` antes del siguiente.
7. Con todos los datos, escribe `delete`. Debe responder `ACK DELETE OK`.
8. Escribe `quit`.

**Los datos** quedan en el fichero `capture_<serie>_<fecha>.csv`, en la misma carpeta. Se abre con Excel.

Si cierras el programa sin querer, no pasa nada: el equipo sigue capturando y guardando. Vuelve a abrirlo; los datos que te falten los pides después con `gaps` y `upload`.

## 6. Si algo falla

| Mensaje | Qué hacer |
|---|---|
| `No se puede conectar ...` | Revisa la dirección del servidor y que el PC tenga Internet |
| `Conexion rechazada por el broker` | Usuario o contraseña incorrectos |
| Conecta, pero el equipo no responde nunca | Revisa el número de serie. Si es correcto, espera unos minutos y repite `status` |
| `START ERROR previous capture not deleted` | Queda una captura anterior. Si ya tienes sus datos, escribe `delete` y luego `start` |
| `START ERROR no modbus channels enabled` | El equipo no tiene el sensor configurado. Avisa a ISURKI |
| `No encuentro IsurlogLPP.py` | Falta ese fichero en la carpeta, junto a `capture.py` |
| `py` no se reconoce | Python no está instalado o no se marcó "Add python.exe to PATH". Reinstala Python |

Para cualquier otra cosa, contacta con ISURKI y envía una foto o copia de lo que sale en la pantalla.
