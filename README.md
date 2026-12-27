Autores: Jonathan Aguilar y Carlos Perez
# Telemetria IoT en Formula 1

## Autores
- **Carlos Perez** – @madvillainism
- **Jonathan Aguilar** – @usuario_github

---

## Introducción y resumen del proyecto

En la Fórmula 1 moderna, el análisis de telemetría en tiempo real permite monitorizar el estado del monoplaza, anticipar anomalías y tomar decisiones de ingeniería desde el muro de boxes. Este proyecto traslada ese concepto al ámbito de **Internet de las Cosas (IoT)** mediante un prototipo extremo a extremo que integra adquisición de datos en el borde (*edge*), mensajería ligera bidireccional, verificación de integridad, persistencia local y visualización en tiempo real.

El sistema utiliza una **ESP32 DevKit V1** programada en **MicroPython** que combina lecturas de un sensor físico (**LDR KY-018**, simulando variación ambiental/pista) con variables de telemetría simuladas. Los datos se envían de forma segura a través de **MQTT (Mosquitto)** hacia un *worker* en **Python**, el cual valida cada mensaje mediante **HMAC-SHA256**, almacena los registros en **SQLite (`carrera_f1.db`)** y permite que **Grafana** represente las métricas en paneles interactivos. Además, el canal es bidireccional: el backend puede emitir alertas hacia los actuadores físicos del nodo (**LED** y **buzzer**).

---

## Arquitectura del sistema

El flujo completo se organiza en cuatro capas:

1. **Capa de percepción y actuación (Edge – ESP32):**
   - **Sensor real:** Módulo LDR KY-018 conectado al pin `GPIO 34` (ADC).
   - **Actuadores:** LED de estado/alerta en `GPIO 2` y buzzer acústico en `GPIO 23`.
   - **Procesamiento local:** Estructuración del *payload* en formato JSON y firma HMAC-SHA256.
2. **Capa de transporte (Red / Broker):**
   - Comunicación Wi-Fi mediante protocolo **MQTT** sobre **Eclipse Mosquitto** (arquitectura publicación/suscripción asíncrona).
3. **Capa de procesamiento y persistencia (Backend):**
   - *Worker* en **Python** encargado de suscribirse a los tópicos de telemetría, verificar la firma **HMAC-SHA256**, almacenar las muestras en **SQLite (`carrera_f1.db`)** y publicar comandos de alerta hacia el nodo.
   - *(Si también conservas el servidor REST en Flask de la versión anterior, indícalo aquí como endpoint auxiliar de ingesta).*
4. **Capa de visualización:**
   - **Grafana** conectado a la base de datos SQLite para monitorizar series temporales, estado de alertas y evolución de la telemetría.

---

## Documentación técnica

El detalle extendido de módulos, tópicos/endpoints y esquema de datos se encuentra en [`docs/arquitectura.md`](docs/arquitectura.md). A modo de resumen:

### Módulos principales
| Módulo | Ubicación | Descripción |
| :--- | :--- | :--- |
| Firmware ESP32 | `firmware/esp32/main.py` | Conexión Wi-Fi, lectura de ADC (`GPIO 34`), generación de telemetría, firma HMAC, publicación MQTT y control de actuadores (`GPIO 2`, `GPIO 23`). |
| Worker de ingesta | `backend/worker.py` | Suscripción MQTT, validación de integridad, inserción en SQLite y envío de alertas bidireccionales. |
| Base de datos | `backend/carrera_f1.db` | Almacenamiento relacional de las lecturas y eventos de carrera (`backend/schema.sql`). |
| Dashboards | `media/` / Grafana | Visualización de métricas en tiempo real y umbrales de alerta. |

### Protocolos y seguridad
- **Protocolo de mensajería:** MQTT (TCP/1883).
- **Formato de intercambio:** JSON.
- **Integridad y autenticación de mensajes:** Firma **HMAC-SHA256** compartida entre el nodo ESP32 y el *worker* Python.
- **Tópicos / APIs:** *(Completar con los nombres exactos de tus tópicos MQTT, por ejemplo: `f1/telemetria`, `f1/alertas`, o tu ruta Flask si aplica).*

### Modelo de datos (ejemplo de payload JSON)
```json
{
  "timestamp": 1730900000,
  "ldr_raw": 2450,
  "velocidad_kmh": 284.5,
  "rpm": 11400,
  "temp_motor": 108.2,
  "hmac": "<firma_sha256_hex>"
}
```
*(Ajustar las claves exactas a las que devuelve tu `main.py` y a las columnas reales de `carrera_f1.db`).*

---

## Puesta en marcha

1. **Configurar el broker Mosquitto:** iniciar el servicio con `infra/mosquitto.conf` (o `docker compose up -d`).
2. **Iniciar el backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   python worker.py
   ```
3. **Cargar el firmware en la ESP32:**
   - Editar las credenciales Wi-Fi, IP del broker y clave HMAC en `firmware/esp32/main.py`.
   - Subir el archivo con Thonny IDE o `mpremote`.
4. **Abrir Grafana:** conectar el *data source* SQLite a `carrera_f1.db` y cargar el dashboard.

---

## Demostración y recursos gráficos

### Montaje hardware (ESP32 + LDR + LED + Buzzer)
![Montaje ESP32](media/montaje_esp32.jpg)

### Dashboard en Grafana
![Dashboard Grafana](media/grafana_dashboard.png)

### Vídeo de funcionamiento
- [Ver demostración en vídeo](media/demo.mp4) *(o enlace a YouTube/Drive si supera el límite de tamaño de GitHub)*.
