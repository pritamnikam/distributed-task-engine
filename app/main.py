from fastapi import FastAPI, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from .database import get_db
from .models import TaskRecord, OutboxEvent
import uuid

app = FastAPI(title="Distributed Task Engine")

@app.post("/tasks/")
async def create_task(payload: dict, db: Session = Depends(get_db)):
    # 1. Start Transaction
    new_task = TaskRecord(id=uuid.uuid4(), payload=payload, status="PENDING")
    
    # 2. Create Outbox Entry (Atomic with Task creation)
    outbox_entry = OutboxEvent(
        payload={"task_id": str(new_task.id), "data": payload}
    )
    
    db.add(new_task)
    db.add(outbox_entry)
    db.commit() # Atomic Commit to PG
    
    return {"task_id": new_task.id, "status": "Accepted"}