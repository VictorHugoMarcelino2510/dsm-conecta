import asyncio
import logging
from amqtt.broker import Broker

logging.basicConfig(level=logging.INFO, format="[BROKER MQTT] %(message)s")

CONFIG = {
    "listeners": {
        "default": {
            "type": "tcp",
            "bind": "127.0.0.1:1883",
        }
    },
    "sys_interval": 10,
    "auth": {
        "allow-anonymous": True,
        "plugins": ["auth_anonymous"],
    },
    "topic-check": {
        "enabled": False,
    },
}

async def iniciar_broker():
    broker = Broker(CONFIG)
    await broker.start()
    logging.info("Broker MQTT rodando em 127.0.0.1:1883 (Ctrl+C para encerrar)")
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        await broker.shutdown()

if __name__ == "__main__":
    try:
        asyncio.run(iniciar_broker())
    except KeyboardInterrupt:
        print("\nBroker encerrado.")