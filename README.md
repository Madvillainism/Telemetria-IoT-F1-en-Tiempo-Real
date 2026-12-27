# Telemetría IoT en Fórmula 1

## Autores
- **[Nombre Apellido 1]** – [@usuario_github](https://github.com/usuario_github)
- **[Nombre Apellido 2]** – [@usuario_github](https://github.com/usuario_github)

---

## Introducción y resumen del proyecto

En la Fórmula 1 moderna, el análisis de telemetría en tiempo real permite monitorizar el rendimiento del monoplaza, detectar anomalías térmicas o mecánicas y coordinar decisiones críticas desde el muro de boxes (*pit wall*). Este proyecto traslada ese concepto al ámbito de **Internet de las Cosas (IoT)** mediante un prototipo extremo a extremo (**v4.0 - Final Validada**) que integra adquisición de datos en el borde (*edge*), mensajería asíncrona bidireccional, persistencia relacional y visualización en tiempo real.

La arquitectura utiliza un modelo de publicación/suscripción **MQTT** sobre **Eclipse Mosquitto (puerto `1883`)**. El nodo embarcado (**ESP32 DevKit V1** en MicroPython con `uasyncio`) combina la lectura física del sensor **LDR (KY-018)** y un **pulsador táctil** con un perfil sinusoidal de telemetría de circuito. Los datos se envían de forma concurrente hacia un *worker* en **Python (`worker_mqtt_f1.py`)**, encargado de almacenar cada *snapshot* en **SQLite (`carrera_f1.db`, tabla `heartbeats`)** y devolver órdenes de actuación hacia el **LED azul integrado** y el **zumbador pasivo PWM**. Finalmente, **Grafana (puerto `3000`)** consume las series temporales con actualización automática cada `1s/2s`.

---

## Estructura del repositorio

```text
Telemetria-IoT-F1-en-Tiempo-Real/
├── backend-infra/
│   ├── worker_mqtt_f1.py      # Suscriptor MQTT + persistencia SQLite + lógica de alertas
│   ├── mosquitto.conf         # Configuración del broker Eclipse Mosquitto (puerto 1883)
│   ├── carrera_f1.db          # Base de datos SQLite (generada en ejecución)
│   └── requirements.txt       # Dependencias Python (paho-mqtt, etc.)
├── docs/
│   └── arquitectura.md        # Documentación técnica detallada (hardware, MQTT, SQL y Grafana)
├── esp32/
│   └── main.py                # Firmware final MicroPython (uasyncio) para ESP32 DevKit V1
├── media/                     # Recursos gráficos de demostración (fotos, capturas y vídeo)
└── README.md                  # Presentación, arquitectura general y guía rápida
```

---

## Resumen técnico (v4.0)

- **Hardware Core (ESP32 DevKit V1):**
  - **Pulsador táctil (`GPIO 26`, `PULL_UP`):** pulsación corta (`< 1s`) inicia carrera; pulsación larga (`≥ 1s`) solicita boxes.
  - **Sensor de luz LDR KY-018 (`GPIO 34`, `ADC1` 11dB):** lectura analógica (`0–4095`) que modula velocidad y DRS.
  - **LED azul integrado (`GPIO 2`):** feedback visual (fijo en HB 1–5, parpadeo `150 ms` en HB 6–8, alerta `120 ms` en HB > 8 o Temp > 110 °C).
  - **Zumbador pasivo PWM (`GPIO 23`, alimentado a `3.3V`):** alarma sonora a `2200 Hz` (`duty 512`) sincronizada con alerta crítica.
- **Protocolo y seguridad:** MQTT (`0.0.0.0:1883`) sobre Eclipse Mosquitto con autenticación (`f1_scuderia`).
- **Tópicos Pub/Sub:**
  - `f1/ferrari/telemetria` (*ESP32 → Worker*): envío periódico cada `1.5s` en modo `EN_CARRERA_VIVO`.
  - `f1/ferrari/comandos` (*Worker → ESP32*): órdenes de actuación (`FIJO_ENCENDIDO`, `PARPADEO_AZUL`, `ALERTA_CRITICA_PARPADEO`, `APAGADO`).
- **Persistencia:** SQLite (`carrera_f1.db`, tabla `heartbeats` con marca de tiempo `datetime('now', 'localtime')`).
- **Visualización:** Grafana (`http://localhost:3000`, auto-refresh `1s/2s`, ventana de 5 minutos) con 4 paneles: Gauge de velocidad, serie temporal multi-variable, estado en pista / `¡ BOX BOX!` y tabla de sectores y DRS.

Consulta el detalle completo en [`docs/arquitectura.md`](docs/arquitectura.md).

---

## Puesta en marcha

1. **Iniciar el broker MQTT (Mosquitto):**
   - Asegurar que el servicio escucha en `0.0.0.0:1883` utilizando `backend-infra/mosquitto.conf` y con regla de entrada permitida en el Firewall.
   - Si creas el fichero de contraseñas desde cero, genera el usuario `f1_scuderia` con:
     ```bash
     mosquitto_passwd -c pwfile f1_scuderia
     ```
2. **Arrancar el worker backend:**
   ```bash
   cd backend-infra
   pip install -r requirements.txt
   python worker_mqtt_f1.py
   ```
3. **Cargar el firmware en la ESP32 DevKit V1:**
   - Editar la IP local del PC en `MQTT_BROKER` dentro de `esp32/main.py`.
   - Subir el archivo como `main.py` desde Thonny IDE.
4. **Visualización en Grafana (`http://localhost:3000`):**
   - Conectar el origen de datos SQLite a `backend-infra/carrera_f1.db`.
   - Activar auto-refresh en `1s` y realizar una pulsación corta en `GPIO 26` para iniciar la carrera.

---

## Demostración y recursos gráficos

Los archivos multimedia se encuentran en la carpeta [`media/`](media/).

### Montaje hardware (ESP32 DevKit V1 + LDR KY-018 + Buzzer PWM)
![Montaje ESP32](media/montaje_esp32.jpg)

### Dashboard en Grafana
![Dashboard Grafana](media/grafana_dashboard.png)

### Vídeo de funcionamiento
- [Ver demostración en vídeo](media/demo.mp4)
