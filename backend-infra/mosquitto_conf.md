# Configuración de Eclipse Mosquitto para Telemetría IoT F1 (v4.0)
# Escucha en todas las interfaces de red (necesario para conexiones desde la ESP32)
listener 1883 0.0.0.0

# Seguridad y autenticación (usuario: f1_scuderia)
allow_anonymous false
password_file /mosquitto/config/pwfile

# Nota: En Windows (instalación nativa), sustituye la línea anterior por la ruta real, por ejemplo:
# password_file C:\Program Files\mosquitto\pwfile

# Persistencia de mensajes en disco
persistence true
persistence_location /mosquitto/data/

# Registro de eventos (logs)
log_dest file /mosquitto/log/mosquitto.log
log_dest stdout
log_type error
log_type warning
log_type notice
log_type information
connection_messages true