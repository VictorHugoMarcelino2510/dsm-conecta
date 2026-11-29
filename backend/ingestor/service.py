import json
import sqlite3
import logging
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

from backend.ingestor.validator import validar_mensagem, ContratoInvalidoError
from backend.ingestor.database import get_connection, init_db

logging.basicConfig(level=logging.INFO, format="[INGESTOR] %(message)s")

BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1883
TOPICO_ASSINATURA = "dsm/prod/#"

def processar_e_persistir(payload_bruto: str) -> bool:
    """Valida, deduplica e grava uma mensagem JSON na série temporal."""
    try:
        dados = json.loads(payload_bruto)
        msg = validar_mensagem(dados)
    except (json.JSONDecodeError, ContratoInvalidoError) as erro:
        # RF17: descartar mensagens malformadas e registrar em log estruturado
        logging.warning(json.dumps({"status": "descartada", "motivo": str(erro)}))
        return False

    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now(timezone.utc).isoformat()
    particao_dia = str(msg["timestamp"])[:10]

    try:
        cur.execute(
            """
            INSERT INTO telemetria (
                event_id, session_id, category, origin,
                timestamp, particao_dia, schema_version, payload_json, ingested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                msg["event_id"],
                msg["session_id"],
                msg["category"],
                msg["origin"],
                msg["timestamp"],
                particao_dia,
                str(msg["schema_version"]),
                json.dumps(msg["payload"], ensure_ascii=False),
                agora,
            ),
        )
        conn.commit()
        logging.info(json.dumps({"status": "persistida", "event_id": msg["event_id"], "category": msg["category"]}))
        return True
    except sqlite3.IntegrityError:
        # RNF07 / RF17: ignora duplicadas sem quebrar
        logging.warning(json.dumps({"status": "duplicada", "event_id": msg["event_id"]}))
        return False
    finally:
        conn.close()

def on_connect(client, userdata, flags, reason_code, properties=None):
    logging.info(f"Conectado ao broker MQTT ({BROKER_HOST}:{BROKER_PORT}). Assinando {TOPICO_ASSINATURA}")
    client.subscribe(TOPICO_ASSINATURA, qos=1)

def on_message(client, userdata, msg):
    processar_e_persistir(msg.payload.decode("utf-8", errors="replace"))

def iniciar_ingestor():
    init_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="dsm_ingestor_01")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_forever()

if __name__ == "__main__":
    iniciar_ingestor()