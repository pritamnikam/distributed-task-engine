from datetime import datetime, timezone
import time
from confluent_kafka import Producer
from sqlalchemy.exc import OperationalError
from .database import SessionLocal
from .models import OutboxEvent
from .config import settings

def run_relay():
    # 1. Wait for Kafka to be ready
    print("Initializing Kafka producer...")
    producer_config = {'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS}
    # producer = Producer(producer_config)
    producer = None
    
    while producer is None:
        try:
            producer = Producer(producer_config)
            print("Kafka producer initialized.")
        except Exception as e:
            print(f"Waiting for Kafka... {e}")
            time.sleep(3)

    # 2. Main Loop with DB resilience
    print("Starting Relay loop...")
    while True:
        db = SessionLocal()
        try:
            # Change the filter line in app/relay.py
            events = db.query(OutboxEvent).filter(OutboxEvent.processed == None).all()
           
            for event in events:
                producer.produce('task_topic', str(event.payload))
                event.processed = datetime.now(timezone.utc)
                db.commit()
                print(f"Relayed event {event.id}")
            
            producer.flush()
        except OperationalError:
            print("Postgres not ready, retrying in 5s...")
            time.sleep(5)
        except Exception as e:
            print(f"Relay Error: {e}")
            time.sleep(5)
        finally:
            db.close()
        
        time.sleep(2) # Polling interval