import uuid
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import get_db, init_db
from .models import TaskRecord, OutboxEvent

app = FastAPI(title="Distributed Task Engine")

# This creates the tables on application startup
@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/")
def read_root():
    return {"status": "online"}

@app.post("/tasks/")
async def create_task(data: dict, db: Session = Depends(get_db)):
    task_id = uuid.uuid4()
    
    # 1. Create the Task record
    new_task = TaskRecord(id=task_id, payload=data, status="PENDING")
    
    # 2. Create the Outbox record (The intent to notify Kafka)
    outbox_entry = OutboxEvent(
        payload={"task_id": str(task_id), "data": data}
    )
    
    db.add(new_task)
    db.add(outbox_entry)
    db.commit() # Atomic: both succeed or both fail
    
    return {"task_id": task_id, "status": "queued"}