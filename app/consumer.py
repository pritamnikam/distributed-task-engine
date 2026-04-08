import time
import json
import ast
import logging
from confluent_kafka import Consumer
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_consumer():
    from app.worker import spawn_k8s_job # Delayed import

    conf = {
        'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
        'group.id': 'task-engine-group',
        'auto.offset.reset': 'earliest'
    }

    consumer = Consumer(conf)
    consumer.subscribe(['task_topic'])

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None or msg.error(): continue

            payload_raw = msg.value().decode('utf-8')
            
            try:
                # Attempt to parse as Dict
                try:
                    payload_dict = json.loads(payload_raw)
                except json.JSONDecodeError:
                    payload_dict = ast.literal_eval(payload_raw)

                # Send to Celery
                spawn_k8s_job.delay(payload_dict)
                logger.info(f"Dispatched task to worker: {payload_dict.get('task_id')}")
            
            except Exception as e:
                logger.error(f"Processing error: {e}")

    finally:
        consumer.close()

if __name__ == "__main__":
    run_consumer()