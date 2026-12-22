#!/usr/bin/env python3
import sys
import time
import base64    # Necesario para LoRaWAN
import binascii  # Necesario para LoRaWAN
# Asegúrate de que IsurlogLPP.py es accesible y tiene decodeIsurlogLPP
import IsurlogLPP
from datetime import datetime, timezone # Necesario para parsear timestamp LoRaWAN

def parse_rfc3339_to_ns(timestamp_str):
    """Convierte un timestamp RFC3339/ISO8601 a nanosegundos desde la época Unix."""
    try:
        timestamp_str = timestamp_str.replace('Z', '+00:00')
        if '.' in timestamp_str:
            ts_parts = timestamp_str.split('.')
            # Mantener solo 6 dígitos de fracción de segundo para fromisoformat
            fractional_part = ts_parts[1][:6]
            timezone_part = ts_parts[1][len(fractional_part):] # Conservar la zona horaria
            timestamp_str = ts_parts[0] + '.' + fractional_part + timezone_part

        dt_object = datetime.fromisoformat(timestamp_str)
        return int(dt_object.timestamp() * 1000000000)
    except Exception as e:
        print(f"Error parsing RFC3339 timestamp '{timestamp_str}': {e}", file=sys.stderr)
        return int(time.time() * 1000000000) # Fallback

def format_line_protocol(measurement, tags, fields, timestamp_ns):
    """Formatea los datos en InfluxDB Line Protocol."""
    if not fields:
        print("Warning: No fields to format for InfluxDB.", file=sys.stderr)
        return None # No escribir si no hay campos

    tag_set = ",".join([f"{k}={v}" for k, v in tags.items()])
    field_set = []
    valid_field_found = False
    for k, v in fields.items():
        if v is None: # Omitir campos con valor None
            continue
        # Formatear correctamente valores para InfluxDB
        if isinstance(v, bool):
            field_set.append(f"{k}={str(v).lower()}")
            valid_field_found = True
        elif isinstance(v, str):
             try:
                 # Intentar convertir a float si parece número, si no, error (no enviar strings arbitrarios como fields)
                float_val = float(v)
                field_set.append(f"{k}={float_val}")
                valid_field_found = True
             except (ValueError, TypeError):
                print(f"Warning: Skipping non-numeric/boolean field {k}='{v}'", file=sys.stderr)
        elif isinstance(v, (int, float)):
             field_set.append(f"{k}={v}")
             valid_field_found = True

    if not valid_field_found:
         print("Warning: No valid fields to write to InfluxDB after type checking.", file=sys.stderr)
         return None

    return f"{measurement},{tag_set} {','.join(field_set)} {timestamp_ns}"


def split_segments(decoded_data):
    """
    v10: parte la lista decodificada en segmentos (uno por muestra).
    Cada 'addUnixTime' abre un segmento nuevo; los ítems anteriores al primer
    'addUnixTime' van al primer segmento y los posteriores al último (p. ej.
    ModemData) van al último. Con 0 o 1 'addUnixTime' sale un único segmento
    con todos los ítems, como en v9.
    Devuelve una lista de (payload_timestamp, sensor_readings).
    """
    segments = []
    payload_timestamp = None
    sensor_readings = []
    for item in decoded_data:
        if isinstance(item, dict) and item.get('name') == 'addUnixTime':
            if payload_timestamp is not None:
                segments.append((payload_timestamp, sensor_readings))
                sensor_readings = []
            payload_timestamp = int(item.get('value', 0))
        elif isinstance(item, dict):
            sensor_readings.append(item)
    segments.append((payload_timestamp, sensor_readings))
    return segments


def build_fields(sensor_readings):
    """Prepara los fields de InfluxDB de un segmento (misma lógica que v9)."""
    # Preparar diccionario de fields para InfluxDB
    influx_fields = {}
    # Definir TODOS los campos posibles esperados
    all_possible_fields = [
        "AnalogInput0", "AnalogInput1", "AnalogInput2", "AnalogInput3",
        "AnalogInput4", "AnalogInput5", "AnalogInput6", "AnalogInput7",
        "DigitalInput0", "DigitalInput1", "DigitalInput2", "DigitalInput3",
        "ModbusInput0", "ModbusInput1", "ModbusInput2",
        "ModbusInput3", "ModbusInput4", "ModbusInput5", "ModbusInput6",
        "ModbusInput7", "ModbusInput8",
        "TemperatureSensor0", "HumiditySensor0", "TemperatureSensor1", "HumiditySensor1",
        "TemperatureSensor2", "HumiditySensor2",
        "TemperatureInput0", "VoltageInput0", "SoCInput0", "CRateInput0",
        "DigitalOutput0", "DigitalOutput1", "DigitalOutput2", "DigitalOutput3",
        "DigitalOutput4", "DigitalOutput5", "DigitalOutput6", "ModemData0", "ModemData1",
        "AccelerometerX0", "AccelerometerY0", "AccelerometerZ0", "ScriptError0", "ScriptError1",
        "ScriptError2", "ScriptError3", "ScriptError4", "ScriptError5"

    ]
    for field in all_possible_fields:
        influx_fields[field] = None # Inicializar a None

    for item in sensor_readings:
        channel = str(item.get('channel', 'unknown'))
        value = item.get('value')
        name = item.get('name', 'unknown_sensor')

        if name == "addAccelerometer":
            # El acelerómetro trae una lista/tupla: [x, y, z]
            # Creamos tres entradas separadas para InfluxDB
            influx_fields[f"AccelerometerX{channel}"] = value[0]
            influx_fields[f"AccelerometerY{channel}"] = value[1]
            influx_fields[f"AccelerometerZ{channel}"] = value[2]
        else:
            # Lógica original para el resto de sensores
            sensor_type = name.replace("add", "")
            if sensor_type == "ModbusGenericInput":  # Mismo campo que addModbusInput
                sensor_type = "ModbusInput"
            field_name = f"{sensor_type}{channel}"
            if field_name in influx_fields:
                influx_fields[field_name] = value
            else:
                print(f"Warning: Unknown field name generated: {field_name}", file=sys.stderr)

    # Filtrar campos que son None para no enviarlos a InfluxDB
    influx_fields_filtered = {k: v for k, v in influx_fields.items() if v is not None}

    return influx_fields_filtered


def process_payload(hex_payload):
    """Decodifica LPP y prepara datos para InfluxDB.
    v10: devuelve una lista de (timestamp, fields), una por segmento (ver split_segments)."""
    try:
        decoded_data = IsurlogLPP.decodeIsurlogLPP(hex_payload)
        if not decoded_data:
            print(f"Warning: Payload '{hex_payload}' decoded to empty list.", file=sys.stderr)
            return [(None, None)] # No timestamp, no fields

        return [(payload_timestamp, build_fields(sensor_readings))
                for payload_timestamp, sensor_readings in split_segments(decoded_data)]

    except Exception as e:
        print(f"Error during LPP decoding or field preparation: {e}", file=sys.stderr)
        return [(None, None)]

# --- Main Processing Logic ---
if __name__ == "__main__":
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        print(f"Raw input received: {line}", file=sys.stderr)

        try:
            # Parse InfluxDB Line Protocol input from Telegraf
            parts = line.split()
            if len(parts) < 2:
                print(f"Error: Invalid Line Protocol format: {line}", file=sys.stderr)
                continue

            measurement_tags = parts[0]
            fields_part = parts[1]
            telegraf_timestamp_ns = None # Timestamp de Telegraf (puede faltar)
            try:
                telegraf_timestamp_ns = int(parts[2])
            except (IndexError, ValueError):
                print(f"Warning: Could not parse timestamp from Line Protocol: {line}", file=sys.stderr)
                # Usaremos la hora actual del servidor como último recurso si todo falla

            # Parse tags
            tags_dict = {}
            measurement = measurement_tags.split(",")[0]
            for tag in measurement_tags.split(",")[1:]:
                if "=" in tag:
                    key, value = tag.split("=", 1)
                    tags_dict[key] = value

            # Parse fields
            fields_dict = {}
            for field in fields_part.split(","):
                if "=" in field:
                    key, value = field.split("=", 1)
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    fields_dict[key] = value

            # --- Determinar la Fuente y Extraer Payload Hex ---
            source_type = tags_dict.get("source_type")
            topic = tags_dict.get("topic")
            device_id = None
            hex_payload = None
            network_time_str = None # Timestamp de red (solo LoRaWAN)

            if not source_type or (source_type != "ntn-nbiot" and not topic):
                print("Error: Missing 'source_type' or 'topic' tag.", file=sys.stderr)
                continue

            if source_type == "nbiot":
                print("Processing NB-IoT data...", file=sys.stderr)
                device_id = topic.split("/")[-1]
                hex_payload = fields_dict.get("value")
                if not hex_payload:
                    print("Error: 'value' field (hex payload) not found for NB-IoT.", file=sys.stderr)
                    continue
                
            elif source_type == "ntn-nbiot":
                print("Processing NTN Satellite data...", file=sys.stderr)
                raw_value = fields_dict.get("value") # Recibe "c-868:0106..."
                
                if raw_value and ":" in raw_value:
                    try:
                        device_id, hex_payload = raw_value.split(":", 1)
                        print(f"NTN Device Identified: {device_id}", file=sys.stderr)
                    except ValueError:
                        print(f"Error: Invalid NTN payload format: {raw_value}", file=sys.stderr)
                        continue
                else:
                    print(f"Error: Missing separator ':' in NTN payload: {raw_value}", file=sys.stderr)
                    continue

            elif source_type == "lorawan":
                print("Processing LoRaWAN data...", file=sys.stderr)
                base64_payload = fields_dict.get("data")
                device_id = fields_dict.get("deviceInfo_deviceName") # Obtener de fields
                if not device_id: # Fallback a tags
                     device_id = tags_dict.get("deviceInfo_deviceName")
                network_time_str = fields_dict.get("time") # Obtener el timestamp de red

                if not base64_payload or not device_id:
                    missing = ["'data'(base64)" if not base64_payload else "",
                               "'deviceInfo_deviceName'" if not device_id else ""]
                    print(f"Error: Missing {', '.join(filter(None, missing))} field/tag for LoRaWAN.", file=sys.stderr)
                    continue

                try:
                    payload_bytes = base64.b64decode(base64_payload)
                    hex_payload = binascii.hexlify(payload_bytes).decode('ascii')
                except (binascii.Error, ValueError, TypeError) as e:
                    print(f"Error decoding base64 payload: {e}", file=sys.stderr)
                    continue

            else:
                print(f"Error: Unknown source_type: {source_type}", file=sys.stderr)
                continue

            # --- Decodificar LPP y Preparar Datos ---
            if not hex_payload or not device_id:
                print(f"Error: Missing hex_payload or device_id before processing.", file=sys.stderr)
                continue

            # v10: una línea por segmento (un payload de captura rápida lleva varias muestras,
            # cada una con su addUnixTime). Con 0 o 1 addUnixTime hay un solo segmento, como en v9.
            for payload_timestamp_unix, influx_fields in process_payload(hex_payload):

                # --- Determinar Timestamp Final para InfluxDB ---
                final_timestamp_ns = None
                if payload_timestamp_unix is not None:
                    final_timestamp_ns = int(payload_timestamp_unix * 1000000000)
                    print(f"Using timestamp from LPP payload: {payload_timestamp_unix}", file=sys.stderr)
                elif source_type == "lorawan" and network_time_str:
                    # Fallback para LoRaWAN: usar timestamp de red si LPP no tiene
                    final_timestamp_ns = parse_rfc3339_to_ns(network_time_str)
                    print(f"Warning: No timestamp in LoRaWAN LPP, using network time: {network_time_str}", file=sys.stderr)
                elif telegraf_timestamp_ns:
                    # Fallback general: usar timestamp de Telegraf
                    final_timestamp_ns = telegraf_timestamp_ns
                    print(f"Warning: No timestamp in LPP payload, using Telegraf time.", file=sys.stderr)
                else:
                    # Último recurso: usar hora actual del servidor
                    final_timestamp_ns = int(time.time() * 1000000000)
                    print(f"Warning: No valid timestamp found, using current server time.", file=sys.stderr)


                # --- Formatear y Escribir Salida para InfluxDB ---
                if influx_fields:
                    influx_tags = {"isurlog_id": device_id, "source": source_type}
                    # Añadir dev_eui si es LoRaWAN y está disponible
                    if source_type == "lorawan":
                        dev_eui = fields_dict.get("deviceInfo_devEui") or tags_dict.get("deviceInfo_devEui")
                        if dev_eui:
                            influx_tags["dev_eui"] = dev_eui

                    influx_line = format_line_protocol(measurement, influx_tags, influx_fields, final_timestamp_ns)
                    if influx_line:
                        print(influx_line) # Salida para Telegraf
                        sys.stdout.flush()
                else:
                     print("Warning: No fields processed for InfluxDB.", file=sys.stderr)

        except Exception as e:
            print(f"FATAL: Error processing line '{line}': {e}", file=sys.stderr)
