import os
from celery import Celery
from kubernetes import client, config as k8s_config

app = Celery('tasks', broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))

@app.task(name="execute_k8s_job")
def spawn_k8s_job(task_id, payload):
    # Load K8s config (In-cluster if in pod, else kube-config)
    try:
        k8s_config.load_incluster_config()
    except:
        k8s_config.load_kube_config()

    batch_v1 = client.BatchV1Api()
    
    job_name = f"task-{task_id}"
    job = client.V1Job(
        api_version="batch/v1",
        kind="Job",
        metadata=client.V1ObjectMeta(name=job_name),
        spec=client.V1JobSpec(
            template=client.V1PodTemplateSpec(
                spec=client.V1PodSpec(
                    containers=[
                        client.V1Container(
                            name="executor",
                            image="your-executor-image:latest",
                            env=[
                                client.V1EnvVar(name="TASK_ID", value=str(task_id)),
                                client.V1EnvVar(name="PAYLOAD", value=str(payload))
                            ]
                        )
                    ],
                    restart_policy="Never"
                )
            ),
            backoff_limit=2
        )
    )
    batch_v1.create_namespaced_job(namespace="default", body=job)
    return {"status": "dispatched", "job_name": job_name}