#!/usr/bin/env python3
"""
Probador de los comandos CAPTURE de ISURLOG (modo captura rapida 1 Hz).

Se ejecuta en el PC, NO en el datalogger: no confundir con modules/capture.py,
que es el modulo del equipo. Manual completo en MANUAL_CAPTURA.md. Hace tres cosas:
  1. Publica los comandos (CAPTURE START/STOP/STATUS/UPLOAD/DELETE) en el topic
     de downlink del equipo: <base_topic>/config/<serie>.
  2. Escucha las respuestas en <base_topic>/capture_ack/<serie> y muestra los
     datos que llegan a <base_topic>/datos/<serie>, decodificados con el
     IsurlogLPP.py de data_integration.
  3. Guarda cada muestra en un CSV y detecta huecos, para poder pedirlos con
     CAPTURE UPLOAD.

Requisitos: pip install -r requirements.txt   (paho-mqtt 2.x)

Uso:
  python capture.py --host <broker> --serial c-1234
  (usuario/contrasena: --user/--password, o variables ISURLOG_MQTT_USER /
   ISURLOG_MQTT_PASS; si falta la contrasena se pide por teclado)

Comandos interactivos (escribe "help"):
  start [duracion_s] [periodo_s]   -> CAPTURE START ...
  stop | status | delete           -> CAPTURE STOP / STATUS / DELETE
  upload [t_desde] [t_hasta]       -> CAPTURE UPLOAD ...
  gaps                             -> huecos detectados y el UPLOAD para cada uno
  stats                            -> resumen de lo recibido
  raw <texto>                      -> publica el texto tal cual (p.ej. "Wake")
  quit
"""

import argparse
import contextlib
import csv
import getpass
import io
import os
import sys
import threading
import time
from datetime import datetime, timezone

try:
    import paho.mqtt.client as mqtt
except ImportError:
    sys.exit("Falta paho-mqtt: pip install paho-mqtt")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# IsurlogLPP.py next to this script (operator's PC) first, then the copy in data_integration/.
_LPP_CANDIDATES = [SCRIPT_DIR, os.path.dirname(SCRIPT_DIR)]
DEFAULT_LPP_DIR = next((d for d in _LPP_CANDIDATES if os.path.isfile(os.path.join(d, "IsurlogLPP.py"))),
                       SCRIPT_DIR)
MODBUS_NAMES = ("ModbusInput", "addModbusInput", "addModbusGenericInput")


def now_str():
    return datetime.now().strftime("%H:%M:%S")


def ts_str(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def load_decoder(lpp_dir):
    """Imports decodeIsurlogLPP from the server's IsurlogLPP.py (same decoder as production)."""
    path = os.path.join(lpp_dir, "IsurlogLPP.py")
    if not os.path.isfile(path):
        sys.exit(f"No encuentro IsurlogLPP.py (buscado en {path}). Copialo junto a capture.py "
                 f"o indica su carpeta con --lpp-dir.")
    sys.path.insert(0, lpp_dir)
    import IsurlogLPP
    sys.path.pop(0)

    def decode(hex_payload):
        # The server decoder prints every step to stderr/stdout: keep it quiet here.
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return IsurlogLPP.decodeIsurlogLPP(hex_payload)
    return decode


def split_segments(items):
    """Same rule as decode_payload_v10: every addUnixTime starts a new sample."""
    segments = []
    current = None
    for item in items:
        if item.get("name") == "addUnixTime":
            current = {"ts": int(item["value"]), "items": []}
            segments.append(current)
        else:
            if current is None:
                current = {"ts": None, "items": []}
                segments.append(current)
            current["items"].append(item)
    return segments


class Tester:
    def __init__(self, args, decode):
        self.args = args
        self.decode = decode
        base, ser = args.base_topic, args.serial
        self.t_cmd = f"{base}/config/{ser}"
        self.t_ack = f"{base}/capture_ack/{ser}"
        self.t_cfg_ack = f"{base}/config_ack/{ser}"
        self.t_data = f"{base}/datos/{ser}"
        self.period = args.period
        self.lock = threading.Lock()
        self.capture_ts = set()     # timestamps of capture samples received
        self.duplicates = 0
        self.capture_msgs = 0
        self.normal_msgs = 0
        self.last_capture_msg = None
        self.csv_file = open(args.csv, "a", newline="", encoding="utf-8")
        self.csv = csv.writer(self.csv_file)
        self.csv_is_new = self.csv_file.tell() == 0
        if self.csv_is_new:
            self.csv.writerow(["recibido_local", "ts_unix", "ts_utc", "canal", "tipo", "valor", "duplicado"])

        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=f"capture-pc-{ser}-{os.getpid()}")
        if args.user:
            self.client.username_pw_set(args.user, args.password)
        if args.tls:
            self.client.tls_set(ca_certs=args.cafile)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

    # --- MQTT -----------------------------------------------------------------
    def on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code.is_failure:
            print(f"[{now_str()}] Conexion rechazada por el broker: {reason_code}")
            return
        for t in (self.t_ack, self.t_cfg_ack, self.t_data):
            client.subscribe(t, qos=1)
        print(f"[{now_str()}] Conectado. Escuchando {self.t_ack}, {self.t_cfg_ack} y {self.t_data}")
        print(f"[{now_str()}] Los comandos se publican en {self.t_cmd}")

    def on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        print(f"[{now_str()}] Desconectado del broker ({reason_code}); paho reintenta solo.")

    def on_message(self, client, userdata, msg):
        try:
            text = msg.payload.decode("utf-8", errors="replace").strip()
        except Exception:
            text = repr(msg.payload)
        if msg.topic == self.t_data:
            self.handle_data(text)
        elif msg.topic == self.t_ack:
            print(f"\n[{now_str()}] ACK  {text}")
        else:
            print(f"\n[{now_str()}] {msg.topic}: {text}")

    def handle_data(self, hex_payload):
        try:
            items = self.decode(hex_payload)
        except Exception as e:
            print(f"\n[{now_str()}] DATOS no decodificables ({e}): {hex_payload[:80]}...")
            return
        segments = split_segments(items)
        capture_segs = [s for s in segments if s["ts"] is not None and s["items"]
                        and all(i.get("name") in MODBUS_NAMES for i in s["items"])]
        recv = datetime.now().isoformat(timespec="seconds")

        with self.lock:
            new = dup = 0
            for seg in capture_segs:
                is_dup = seg["ts"] in self.capture_ts
                if is_dup:
                    dup += 1
                else:
                    new += 1
                    self.capture_ts.add(seg["ts"])
                for it in seg["items"]:
                    self.csv.writerow([recv, seg["ts"], ts_str(seg["ts"]), it.get("channel"),
                                       it.get("name"), it.get("value"), int(is_dup)])
            self.duplicates += dup
            self.csv_file.flush()

            if capture_segs:
                self.capture_msgs += 1
                self.last_capture_msg = time.time()
                first, last = capture_segs[0], capture_segs[-1]
                vals = ", ".join(f"ch{i['channel']}={i['value']}" for i in last["items"])
                extra = f", {dup} repetidas" if dup else ""
                print(f"\n[{now_str()}] CAPTURA {len(capture_segs)} muestras ({new} nuevas{extra}) "
                      f"{ts_str(first['ts'])} -> {last['ts'] - first['ts'] + 1}s | ultima: {vals} "
                      f"| total {len(self.capture_ts)}")
            other = len(segments) - len(capture_segs)
            if other:
                self.normal_msgs += 1
                fields = []
                for seg in segments:
                    if seg in capture_segs:
                        continue
                    fields += [f"{i.get('name', '?').replace('add', '')}{i.get('channel')}={i.get('value')}"
                               for i in seg["items"]]
                print(f"\n[{now_str()}] TELEMETRIA NORMAL: {', '.join(fields)}")

    # --- Analysis -------------------------------------------------------------
    def gaps(self):
        with self.lock:
            ts = sorted(self.capture_ts)
        out = []
        for a, b in zip(ts, ts[1:]):
            if b - a > self.period:
                out.append((a + self.period, b - self.period))
        return ts, out

    def print_gaps(self):
        ts, gaps = self.gaps()
        if not ts:
            print("Aun no ha llegado ninguna muestra de captura.")
            return
        if not gaps:
            print(f"Sin huecos entre {ts_str(ts[0])} y {ts_str(ts[-1])}.")
            return
        missing = sum((b - a) // self.period + 1 for a, b in gaps)
        print(f"{len(gaps)} hueco(s), ~{missing} muestras. Para pedirlos (de uno en uno: "
              f"un UPLOAD nuevo sustituye al pendiente):")
        for a, b in gaps:
            print(f"  upload {a} {b}    ({ts_str(a)} -> {ts_str(b)}, {(b - a) // self.period + 1} muestras)")

    def print_stats(self):
        ts, gaps = self.gaps()
        print(f"Mensajes de captura: {self.capture_msgs} | telemetria normal: {self.normal_msgs}")
        print(f"Muestras unicas: {len(ts)} | repetidas: {self.duplicates} | huecos: {len(gaps)}")
        if ts:
            span = ts[-1] - ts[0] + self.period
            print(f"Rango: {ts_str(ts[0])} -> {ts_str(ts[-1])} "
                  f"({len(ts)}/{span // self.period} = {100 * len(ts) * self.period / span:.1f}% completo)")
        if self.last_capture_msg:
            print(f"Ultimo mensaje de captura hace {time.time() - self.last_capture_msg:.0f} s")
        print(f"CSV: {os.path.abspath(self.args.csv)}")

    # --- Commands -------------------------------------------------------------
    def publish(self, text):
        info = self.client.publish(self.t_cmd, text, qos=1, retain=False)
        info.wait_for_publish(timeout=10)
        ok = info.is_published()
        print(f"[{now_str()}] {'Enviado' if ok else 'NO enviado'}: '{text}' -> {self.t_cmd}")

    def run(self):
        try:
            self.client.connect(self.args.host, self.args.port, keepalive=60)
        except OSError as e:
            self.csv_file.close()
            if self.csv_is_new:
                os.remove(self.args.csv)  # don't leave a header-only CSV behind
            sys.exit(f"No se puede conectar a {self.args.host}:{self.args.port} ({e}). "
                     f"Revisa la IP/nombre del broker (--host) y el puerto (--port).")
        self.client.loop_start()
        print("Escribe 'help' para ver los comandos.")
        try:
            while True:
                try:
                    line = input("> ").strip()
                except EOFError:
                    break
                if not line:
                    continue
                word, _, rest = line.partition(" ")
                word = word.lower()
                rest = rest.strip()
                if word in ("quit", "exit", "q"):
                    break
                elif word == "help":
                    print(__doc__.split("Comandos interactivos")[1])
                elif word in ("start", "stop", "status", "upload", "delete"):
                    if word == "start" and len(rest.split()) >= 2:
                        try:
                            self.period = int(rest.split()[1])
                        except ValueError:
                            pass
                    self.publish(f"CAPTURE {word.upper()} {rest}".strip())
                elif word == "gaps":
                    self.print_gaps()
                elif word == "stats":
                    self.print_stats()
                elif word == "raw":
                    if rest:
                        self.publish(rest)
                elif line.upper().startswith("CAPTURE"):
                    self.publish(line)
                else:
                    print("Comando desconocido. Escribe 'help'.")
        except KeyboardInterrupt:
            pass
        finally:
            self.client.loop_stop()
            self.client.disconnect()
            self.csv_file.close()
            print("\nCerrado.")
            self.print_stats()


def main():
    p = argparse.ArgumentParser(description="Probador de comandos CAPTURE de ISURLOG")
    p.add_argument("--host", required=True, help="IP o nombre del broker MQTT")
    p.add_argument("--port", type=int, default=None, help="Puerto (1883, o 8883 con --tls)")
    p.add_argument("--serial", required=True, help="Numero de serie del equipo, p.ej. c-1234")
    p.add_argument("--base-topic", default="isurlog", help="base_topic de dynamic_config (por defecto isurlog)")
    p.add_argument("--user", default=os.environ.get("ISURLOG_MQTT_USER"))
    p.add_argument("--password", default=os.environ.get("ISURLOG_MQTT_PASS"))
    p.add_argument("--tls", action="store_true", help="Conectar con TLS")
    p.add_argument("--cafile", default=None, help="Certificado CA para TLS (opcional)")
    p.add_argument("--period", type=int, default=1, help="Periodo de captura en s, para detectar huecos")
    p.add_argument("--csv", default=None, help="Fichero CSV (por defecto capture_<serie>_<fecha>.csv)")
    p.add_argument("--lpp-dir", default=DEFAULT_LPP_DIR, help="Carpeta con el IsurlogLPP.py del servidor")
    args = p.parse_args()

    if args.port is None:
        args.port = 8883 if args.tls else 1883
    if args.user and not args.password:
        args.password = getpass.getpass(f"Contrasena MQTT para {args.user}: ")
    if args.csv is None:
        args.csv = f"capture_{args.serial}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    Tester(args, load_decoder(args.lpp_dir)).run()


if __name__ == "__main__":
    main()
