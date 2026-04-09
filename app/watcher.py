import logging
from kubernetes import client, config, watch
from .database import SessionLocal
from .models import TaskRecord

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def watch_jobs():
    # 1. Load K8s Config
    try:
        config.load_incluster_config()
    except:
        config.load_kube_config()

    # --- ADD THIS OVERRIDE ---
    configuration = client.Configuration.get_default_copy()
    # Direct the traffic to the host machine
    configuration.host = "https://host.docker.internal:64375" 
    configuration.verify_ssl = False 
    client.Configuration.set_default(configuration)
    # -------------------------
    
    batch_v1 = client.BatchV1Api()
    w = watch.Watch()
    
    logger.info("Starting K8s Job Watcher...")

    # 2. Iterate over Job events in the 'default' namespace
    # We use label_selector if you want to only watch tasks created by this engine
    for event in w.stream(batch_v1.list_namespaced_job, namespace="default"):
        job = event['object']
        event_type = event['type']
        job_name = job.metadata.name

        # Only process jobs created by our engine (naming convention: task-<uuid>)
        if not job_name.startswith("task-"):
            continue

        task_id = job_name.replace("task-", "")
        
        # 3. Determine Status
        new_status = None
        if job.status.succeeded:
            new_status = "COMPLETED"
        elif job.status.failed:
            new_status = "FAILED"

        if new_status:
            logger.info(f"Job {job_name} transitioned to {new_status}")
            update_db_status(task_id, new_status)

def update_db_status(task_id, status):
    db = SessionLocal()
    try:
        task = db.query(TaskRecord).filter(TaskRecord.id == task_id).first()
        if task and task.status != status:
            task.status = status
            db.commit()
            logger.info(f"Updated Task {task_id} in DB to {status}")
    except Exception as e:
        logger.error(f"DB Update failed for {task_id}: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    watch_jobs()