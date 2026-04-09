import os
from celery import Celery
from kubernetes import client, config as k8s_config
from .database import SessionLocal
from .models import TaskRecord

# Initialize Celery with a Result Backend
celery_app = Celery(
    'tasks', 
    broker=os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/0") # Added Backend
)

@celery_app.task(name="execute_k8s_job")
def spawn_k8s_job(payload_dict):
    task_id = payload_dict.get('task_id')
    db = SessionLocal()
    task = None  # Pre-initialize to avoid UnboundLocalError
    
    try:
        # 1. K8s Configuration & Network Override
        try:
            k8s_config.load_incluster_config()
        except:
            k8s_config.load_kube_config()

        # CRITICAL: Point to the host machine gateway
        configuration = client.Configuration.get_default_copy()
        configuration.host = "https://host.docker.internal:64375"
        configuration.verify_ssl = False 
        client.Configuration.set_default(configuration)

        # 2. Fetch Task from DB
        task = db.query(TaskRecord).filter(TaskRecord.id == task_id).first()
        
        batch_v1 = client.BatchV1Api()
        job_name = f"task-{task_id}"
        
        # 3. Define the Job
        job = client.V1Job(
            metadata=client.V1ObjectMeta(name=job_name),
            spec=client.V1JobSpec(
                ttl_seconds_after_finished=300,
                template=client.V1PodTemplateSpec(
                    spec=client.V1PodSpec(
                        containers=[
                            client.V1Container(
                                name="executor",
                                image="alpine:3.19",
                                image_pull_policy="IfNotPresent",
                                command=["echo", f"Completed task {task_id}"]
                            )
                        ],
                        restart_policy="Never"
                    )
                )
            )
        )
        
        # 4. Create the Job
        batch_v1.create_namespaced_job(namespace="default", body=job)
        
        if task:
            print(f"Task DISPATCHED: {task_id}")
            task.status = "DISPATCHED"
            db.commit()

        return {"status": "success", "job_name": job_name}

    except Exception as e:
        print(f"Worker Error: {e}")
        # Now 'task' is safe to check because it was initialized to None
        if task:
            print(f"Task FAILED: {task_id}")
            task.status = "FAILED"
            db.commit()
        raise e 
    finally:
        db.close()