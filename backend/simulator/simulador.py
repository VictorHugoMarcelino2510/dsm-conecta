import json
import time
import uuid
import random
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1883

def gerar_evento_totem(contagem: int) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "session_id": f"totem-estande-{random.randint(1, 5)}",
        "category": "sensor",
        "origin": "totem",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "schema_version": "1.0",
        "payload": {"visitantes_detectados": contagem, "luminosidade_lux": random.randint(250, 600)},
    }

def enviar_lote(quantidade: int = 10, intervalo: float = 0.2):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="dsm_totem_simulador")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()

    for i in range(1, quantidade + 1):
        evento = gerar_evento_totem(i)
        info = client.publish("dsm/prod/totem/sensor/contagem", json.dumps(evento), qos=1)
        info.wait_for_publish()
        print(f"[SIMULADOR] Enviado evento {i}/{quantidade}: {evento['event_id']}")
        if intervalo > 0:
            time.sleep(intervalo)

    client.loop_stop()
    client.disconnect()

if __name__ == "__main__":
    enviar_lote(quantidade=10, intervalo=0.3)