import time
from confluent_kafka import Producer
from .database import SessionLocal
from .models import OutboxEvent
from .config import settings

def run_relay():
    p = Producer({'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS})
    
    while True:
        db = SessionLocal()
        # Fetch unprocessed events
        events = db.query(OutboxEvent).filter(OutboxEvent.processed == False).all()
        
        for event in events:
            # Publish to Kafka
            p.produce('task_topic', str(event.payload))
            event.processed = True
            db.commit()
            print(f"Relayed event {event.id} to Kafka")
            
        p.flush()
        db.close()
        time.sleep(5) # Poll every 5 seconds