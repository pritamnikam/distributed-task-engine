import os
from celery import Celery
from kubernetes import client, config as k8s_config

celery_app = Celery('tasks', broker=os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0"))

@celery_app.task(name="execute_k8s_job")
def spawn_k8s_job(payload_dict):
    task_id = payload_dict.get('task_id')
    
    # Load K8s Config
    try:
        k8s_config.load_incluster_config()
    except:
        k8s_config.load_kube_config()


    # Override the host to point to your machine from inside Docker
    configuration = client.Configuration.get_default_copy()
    configuration.host = "https://host.docker.internal:64375"
    configuration.verify_ssl = False # Often needed for local dev certs
    client.Configuration.set_default(configuration)

    batch_v1 = client.BatchV1Api()
    job_name = f"task-{task_id}"

    
    # Job definition
    job = client.V1Job(
        metadata=client.V1ObjectMeta(name=job_name),
        spec=client.V1JobSpec(
            template=client.V1PodTemplateSpec(
                spec=client.V1PodSpec(
                    containers=[
                        client.V1Container(
                            name="executor",
                            image="alpine:3.19",
                            image_pull_policy="IfNotPresent",  # CRITICAL CHANGE
                            command=["echo", f"Processing {task_id}"]
                        )
                    ],
                    restart_policy="Never"
                )
            )
        )
    )
    
    batch_v1.create_namespaced_job(namespace="default", body=job)
    return f"Job {job_name} created."