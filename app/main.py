import uuid
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import get_db, init_db
from .models import TaskRecord, OutboxEvent
from celery.result import AsyncResult
from .worker import celery_app

app = FastAPI(title="Distributed Task Engine")

# This creates the tables on application startup
@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/tasks/{task_id}")
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    # 1. Check our Source of Truth (Postgres)
    task = db.query(TaskRecord).filter(TaskRecord.id == task_id).first()
    
    if not task:
        return {"error": "Task not found"}

    # 2. Check Celery for low-level execution details if needed
    # (Optional: Only if you need the specific worker traceback)
    
    return {
        "task_id": task.id,
        "db_status": task.status,
        "payload": task.payload,
        "created_at": task.created_at
    }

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