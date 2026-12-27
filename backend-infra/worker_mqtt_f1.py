import json
import sqlite3
import paho.mqtt.client as mqtt

# --- CONFIGURACIÓN DEL BROKER MQTT ---
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_USER = "f1_scuderia"
MQTT_PASS = "F1_SECRET_2026"

TOPIC_TELEMETRIA = "f1/ferrari/telemetria"
TOPIC_COMANDOS = "f1/ferrari/comandos"
DB_NAME = "carrera_f1.db"


def init_db():
  """Inicializa la base de datos SQLite con la estructura para Grafana."""
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS heartbeats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT (datetime('now', 'localtime')),
            secuencia INTEGER,
            modo TEXT,
            neumaticos TEXT,
            temperatura_motor INTEGER,
            ldr_luz INTEGER,
            velocidad_kmh INTEGER,
            rpm_motor INTEGER,
            sector_pista TEXT,
            drs_activo INTEGER,
            necesita_pits INTEGER,
            led_estado TEXT
        )
    """)
  conn.commit()
  conn.close()


init_db()


def guardar_en_sqlite(secuencia, estado, led_estado):
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()
  cursor.execute(
      """
        INSERT INTO heartbeats (
            secuencia, modo, neumaticos, temperatura_motor, ldr_luz,
            velocidad_kmh, rpm_motor, sector_pista, drs_activo,
            necesita_pits, led_estado
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
      (
          secuencia,
          estado.get("modo", ""),
          estado.get("neumaticos", ""),
          estado.get("temperatura_motor_c", 90),
          estado.get("ldr_luz", 0),
          estado.get("velocidad_kmh", 0),
          estado.get("rpm_motor", 0),
          estado.get("sector_pista", "Sector 1"),
          1 if estado.get("drs_activo") else 0,
          1 if estado.get("necesita_pits") else 0,
          led_estado,
      ),
  )
  conn.commit()
  conn.close()


def on_connect(client, userdata, flags, reason_code, properties=None):
  print(
      f"[MQTT WORKER] Conectado al Broker (rc={reason_code}). Suscrito a:"
      f" {TOPIC_TELEMETRIA}"
  )
  client.subscribe(TOPIC_TELEMETRIA)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties=None):
  print(f"[MQTT WORKER] Desconectado del Broker (rc={reason_code}). Reintentando...")


def on_message(client, userdata, msg):
  try:
    data = json.loads(msg.payload.decode("utf-8"))
    tipo_envio = data.get("tipo_envio", "")
    secuencia = data.get("secuencia", 0)
    estado = data.get("estado_actual", {})

    if tipo_envio == "HEARTBEAT_SNAPSHOT":
      temperatura = estado.get("temperatura_motor_c", 90)

      # Lógica del muro de boxes sincronizada con tarea_actuadores() en main.py
      if temperatura > 110 or secuencia > 8:
        accion_led = "ALERTA_CRITICA_PARPADEO"
        activar_buzzer = "ON"
      elif secuencia > 5:
        accion_led = "PARPADEO_AZUL"
        activar_buzzer = "OFF"
      else:
        accion_led = "FIJO_ENCENDIDO"
        activar_buzzer = "OFF"

      guardar_en_sqlite(secuencia, estado, accion_led)

      comando_retorno = json.dumps({
          "accion_led": accion_led,
          "buzzer": activar_buzzer,
          "secuencia_ack": secuencia,
      })
      client.publish(TOPIC_COMANDOS, comando_retorno)
      print(
          f"[HB #{secuencia}] Temp: {temperatura}°C | Vel:"
          f" {estado.get('velocidad_kmh')} km/h -> LED: {accion_led} | Buzzer:"
          f" {activar_buzzer}"
      )

    elif tipo_envio == "PAQUETE_COMPLETO_COMPORTAMIENTO":
      guardar_en_sqlite(secuencia, estado, "APAGADO")
      comando_apagado = json.dumps({
          "accion_led": "APAGADO",
          "buzzer": "OFF",
          "secuencia_ack": secuencia,
      })
      client.publish(TOPIC_COMANDOS, comando_apagado)
      print(
          "[PAQUETE PITS] Entrada a boxes registrada -> Orden APAGADO / OFF"
          " enviada."
      )

  except Exception as e:
    print("[ERROR PROCESANDO MENSAJE MQTT]:", e)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set(MQTT_USER, MQTT_PASS)
client.reconnect_delay_set(min_delay=1, max_delay=10)
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_message = on_message

print("Iniciando Worker MQTT y conectando al servidor...")
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_forever()