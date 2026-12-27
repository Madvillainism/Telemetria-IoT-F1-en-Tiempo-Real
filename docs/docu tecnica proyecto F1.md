# Documentación Técnica y Arquitectura del Sistema (v3.0 - MQTT & Alertas)

**Proyecto:** Telemetría IoT F1 en Tiempo Real (MQTT)  
**Hardware Core:** ESP32 DevKit V1 + LDR KY-018 + Pulsador + LED + Buzzer  
**Backend & Broker:** Worker Python (`worker_mqtt_f1.py`, `paho-mqtt`) + Eclipse Mosquitto  
**Base de datos:** SQLite (`carrera_f1.db`)  
**Visualización:** Dashboard Grafana (puerto `3000`)

---

## 1. Arquitectura asíncrona basada en MQTT

El sistema evoluciona desde una arquitectura síncrona basada en HTTP/Flask hacia un modelo **publicación/suscripción asíncrono** mediante el broker **Eclipse Mosquitto (puerto `1883`)**.

- La **ESP32 DevKit V1** publica de forma no bloqueante los paquetes de telemetría junto con la lectura analógica del sensor **LDR KY-018** y el estado del pulsador físico.
- El *worker* central **`worker_mqtt_f1.py`** se suscribe a los datos entrantes, los almacena de forma transaccional en **SQLite (`carrera_f1.db`)** con inserción automática de *timestamp* local, evalúa condiciones de carrera/boxes y publica órdenes bidireccionales de vuelta hacia la ESP32.

### Topología Pub/Sub

| Dirección | Tópico MQTT | Función |
| :--- | :--- | :--- |
| **ESP32 → Worker** | `f1/ferrari/telemetria` | Publicación periódica de métricas de telemetría, valor LDR y estado de boxes. |
| **Worker → ESP32** | `f1/ferrari/comandos` | Envío de órdenes de retorno para activar feedback visual/acústico (LED y buzzer). |

---

## 2. Mapa de conexiones de hardware (ESP32 DevKit V1)

| Componente | Pin ESP32 | Configuración eléctrica / Notas técnicas |
| :--- | :--- | :--- |
| **Pulsador de control (Modo / Boxes)** | `GPIO 26` | Conectado entre `GPIO 26` y `GND`, utilizando resistencia interna `PULL_UP`. |
| **Sensor de luz LDR (KY-018)** | `GPIO 34` | Pin `S` a `GPIO 34` (`ADC1_CH6` con atenuación de `11 dB`), `+` a `3.3V` y `-` a `GND`. |
| **LED integrado de estado** | `GPIO 2` | LED azul propio de la placa utilizado como indicador visual de feedback. |
| **Zumbador de alerta (Buzzer)** | `GPIO 23` | Pin de señal a `GPIO 23` (*evitar `GPIO 35`, ya que es de solo entrada*), alimentación a `3.3V/5V` y `GND`. |

---

## 3. Modelo de datos (SQLite: `carrera_f1.db`)

Los registros de telemetría se persisten en la tabla **`heartbeats`**. A partir de las consultas empleadas en Grafana, las columnas principales utilizadas son:

| Columna | Tipo conceptual | Descripción |
| :--- | :--- | :--- |
| `id` | Entero (autoincremental) | Identificador único secuencial de la lectura. |
| `timestamp` | Fecha/hora local | Marca de tiempo registrada al insertar la trama. |
| `velocidad_kmh` | Numérico (float) | Velocidad instantánea del monoplaza en km/h. |
| `temperatura_motor` | Numérico (float) | Temperatura del motor en °C. |
| `ldr_luz` | Numérico (int/float) | Lectura del sensor LDR KY-018 (`GPIO 34`). |
| `necesita_pits` | Booleano / Entero (`0`/`1`) | Indicador de entrada a boxes (`1`: `¡BOX BOX!`, `0`: `EN PISTA`). |

---

## 4. Configuración y consultas SQL en Grafana

El dashboard en Grafana (puerto `3000`) se actualiza automáticamente en tiempo real (*Auto-refresh* configurado a `1s` / `5s`) conectado directamente al fichero SQLite `carrera_f1.db`.

### Panel A: Tacómetro / Gauge de Velocidad
```sql
SELECT
    timestamp AS time,
    velocidad_kmh AS "Velocidad (km/h)"
FROM heartbeats
WHERE timestamp IS NOT NULL
ORDER BY id DESC
LIMIT 1;
```

### Panel B: Serie Temporal Combinada
```sql
SELECT
    datetime(timestamp) AS time,
    velocidad_kmh AS "Velocidad (km/h)",
    temperatura_motor AS "Temp Motor (°C)",
    ldr_luz AS "LDR"
FROM heartbeats
WHERE timestamp IS NOT NULL
ORDER BY timestamp ASC;
```

### Panel C: Indicador Pits BOX (Stat)
```sql
SELECT
    DATETIME('now', 'localtime') AS time,
    CASE
        WHEN necesita_pits = 1 THEN '¡BOX BOX!'
        ELSE 'EN PISTA'
    END AS value
FROM heartbeats
WHERE timestamp IS NOT NULL
ORDER BY id DESC
LIMIT 1;
```