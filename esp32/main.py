import json
import math
import network
import time
import uasyncio as asyncio
import urandom
from machine import ADC, Pin
from umqtt.simple import MQTTClient

# --- CONFIGURACIÓN WI-FI Y MQTT ---
SSID_WIFI = "TendaCP"
PASS_WIFI = "12345678"

MQTT_BROKER = "192.168.1.131"
MQTT_CLIENT_ID = "ESP32_FERRARI_SF24"
MQTT_USER = b"f1_scuderia"
MQTT_PASS = b"F1_SECRET_2026"

TOPIC_PUB = b"f1/ferrari/telemetria"
TOPIC_SUB = b"f1/ferrari/comandos"

# --- HARDWARE ---
button = Pin(26, Pin.IN, Pin.PULL_UP)
ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)

led_placa = Pin(2, Pin.OUT)  # LED azul integrado en GPIO 2
buzzer = Pin(23, Pin.OUT)  # Pin 'S' del buzzer en GPIO 23
buzzer.value(0)

estado_led_actual = "APAGADO"
estado_buzzer = "OFF"
tiempo_inicio_presion = 0
comando_pendiente = None

f1_estado = {
    "coche": "Ferrari-SF24",
    "modo": "EN_GARAGE",
    "neumaticos": "Soft (Nuevos)",
    "necesita_pits": False,
    "temperatura_motor_c": 92,
    "ldr_luz": 0,
    "velocidad_kmh": 0,
    "rpm_motor": 4000,
    "sector_pista": "Pit Lane",
    "drs_activo": False,
    "heartbeat_activos": False,
}


def manejador_boton(pin):
  global tiempo_inicio_presion, comando_pendiente
  if pin() == 0:
    tiempo_inicio_presion = time.ticks_ms()
  else:
    if tiempo_inicio_presion > 0:
      duracion = time.ticks_diff(time.ticks_ms(), tiempo_inicio_presion)
      tiempo_inicio_presion = 0
      comando_pendiente = "SHORT" if duracion < 1000 else "LONG"


button.irq(
    trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=manejador_boton
)

# --- CONEXIÓN WI-FI ---
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID_WIFI, PASS_WIFI)
while not wlan.isconnected():
  time.sleep(0.5)
print("Wi-Fi Conectado:", wlan.ifconfig()[0])


# --- CALLBACK ÚNICO DE RECEPCIÓN ASÍNCRONA MQTT ---
def callback_comandos_mqtt(topic, msg):
  global estado_led_actual, estado_buzzer
  try:
    orden = json.loads(msg.decode("utf-8"))
    estado_led_actual = orden.get("accion_led", "APAGADO")
    estado_buzzer = orden.get("buzzer", "OFF")
    print(f"[MQTT CMD] LED: {estado_led_actual} | Buzzer: {estado_buzzer}")
  except Exception as e:
    print("Error parseando comando MQTT:", e)


client = MQTTClient(
    MQTT_CLIENT_ID, MQTT_BROKER, user=MQTT_USER, password=MQTT_PASS
)
client.set_callback(callback_comandos_mqtt)
client.connect()
client.subscribe(TOPIC_SUB)
print(f"Conectado a Broker MQTT y suscrito a {TOPIC_SUB.decode()}")


def simular_telemetria(paso, luz_ldr):
  onda = math.sin(paso * 0.45)
  vel = max(
      95,
      min(
          342,
          int(
              215
              + (onda * 95)
              + ((luz_ldr / 4095.0) * 45)
              + (urandom.getrandbits(4) - 8)
          ),
      ),
  )
  rpm = int(8500 + ((vel - 95) / 247) * 4300)
  drs = True if (vel > 290 and luz_ldr > 1200) else False
  sector = (
      "Sector 1"
      if (paso % 15) < 5
      else ("Sector 2" if (paso % 15) < 10 else "Sector 3")
  )
  return vel, rpm, drs, sector


# --- TAREA 1: CONTROL ASÍNCRONO DEL LED Y DEL BUZZER ---
async def tarea_actuadores():
  while True:
    if estado_led_actual == "ALERTA_CRITICA_PARPADEO":
      nuevo_estado = not led_placa.value()
      led_placa.value(nuevo_estado)
      buzzer.value(1 if (nuevo_estado and estado_buzzer == "ON") else 0)
      await asyncio.sleep_ms(120)

    elif estado_led_actual == "PARPADEO_AZUL":
      nuevo_estado = not led_placa.value()
      led_placa.value(nuevo_estado)
      buzzer.value(1 if (nuevo_estado and estado_buzzer == "ON") else 0)
      await asyncio.sleep_ms(150)

    elif estado_led_actual == "FIJO_ENCENDIDO":
      led_placa.value(1)
      buzzer.value(0)
      await asyncio.sleep_ms(150)

    else:
      led_placa.value(0)
      buzzer.value(0)
      await asyncio.sleep_ms(150)


# --- TAREA 2: TELEMETRÍA Y ESCUCHA MQTT ---
async def tarea_mqtt_telemetria():
  global comando_pendiente, f1_estado, estado_led_actual, estado_buzzer
  heartbeat_contador = 0

  while True:
    client.check_msg()
    luz_actual = ldr.read()
    f1_estado["ldr_luz"] = luz_actual

    if comando_pendiente:
      cmd = comando_pendiente
      comando_pendiente = None

      if cmd == "SHORT":
        heartbeat_contador = 0
        f1_estado["heartbeat_activos"] = True
        f1_estado["modo"] = "EN_CARRERA_VIVO"
        f1_estado["necesita_pits"] = False
        print("[MQTT PUB] Carrera iniciada.")

      elif cmd == "LONG":
        f1_estado["heartbeat_activos"] = False
        f1_estado["modo"] = "BOXES_SOLICITADO"
        f1_estado["necesita_pits"] = True
        estado_led_actual = "APAGADO"
        estado_buzzer = "OFF"
        paquete = {
            "tipo_envio": "PAQUETE_COMPLETO_COMPORTAMIENTO",
            "secuencia": heartbeat_contador,
            "estado_actual": f1_estado,
        }
        client.publish(TOPIC_PUB, json.dumps(paquete))
        print("[MQTT PUB] Paquete completo de Pits publicado.")

    if f1_estado["heartbeat_activos"]:
      heartbeat_contador += 1
      vel, rpm, drs, sector = simular_telemetria(heartbeat_contador, luz_actual)
      f1_estado["velocidad_kmh"] = vel
      f1_estado["rpm_motor"] = rpm
      f1_estado["drs_activo"] = drs
      f1_estado["sector_pista"] = sector
      f1_estado["temperatura_motor_c"] = min(
          114, 96 + int(heartbeat_contador * 0.8)
      )

      snapshot = {
          "tipo_envio": "HEARTBEAT_SNAPSHOT",
          "secuencia": heartbeat_contador,
          "estado_actual": f1_estado,
      }
      client.publish(TOPIC_PUB, json.dumps(snapshot))
      print(f"[MQTT PUB #{heartbeat_contador}] Vel: {vel} km/h | LDR: {luz_actual}")
      await asyncio.sleep(1.5)

    await asyncio.sleep_ms(100)


async def main():
  await asyncio.gather(tarea_actuadores(), tarea_mqtt_telemetria())


try:
  asyncio.run(main())
except KeyboardInterrupt:
  buzzer.value(0)
  led_placa.value(0)
  client.disconnect()
  print("Desconectado de MQTT.")