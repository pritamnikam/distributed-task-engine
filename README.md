# Distributed Task Engine (Python/FastAPI/Celery/K8s)

A production-ready, distributed task engine designed for reliability and scale. This system ensures that every task requested via API is successfully tracked, streamed, and executed as an ephemeral Kubernetes Job, even in the event of partial system failures.

## System Architecture

This project implements the **Transactional Outbox Pattern**. This ensures atomicity between the primary application database and the message broker, preventing data loss if the network or broker (Kafka) is unavailable during a request.

### Workflow
1.  **API (FastAPI)**: Receives task requests and writes to both the `tasks` and `outbox` tables in a single PostgreSQL transaction.
2.  **Relay**: Polls the outbox table and publishes events to **Kafka**, marking them as processed only after a successful ack.
3.  **Consumer**: Subscribes to Kafka, deserializes payloads (with robust fallback parsing), and dispatches work to **Celery**.
4.  **Worker**: Consumes from **Redis**, authenticates with the **Kubernetes API**, and spawns a `Batch/V1` Job.
5.  **Execution**: An ephemeral K8s Pod (Alpine) executes the specific compute logic.

## Tech Stack
* **Framework**: FastAPI (Python 3.11)
* **Database**: PostgreSQL (Persistence) & Redis (Broker)
* **Streaming**: Apache Kafka
* **Task Queue**: Celery
* **Orchestration**: Kubernetes (Jobs API)
* **Containerization**: Docker & Docker Compose

## Getting Started

### Prerequisites
* Docker & Docker Compose
* Local Kubernetes Cluster (Docker Desktop, Kind, or Minikube)
* Python 3.11+

### Installation
1. **Clone the repo**
```bash
git clone https://github.com/pritamnikam/distributed-task-engine.git
cd distributed-task-engine
```

2. **Configure Kubernetes Access**
Ensure your worker service in docker-compose.yml has access to your kubeconfig:

```YAML
volumes:
  - ~/.kube:/root/.kube:ro
```

3. **Spin up the stack**

```Bash
docker-compose up -d --build
```

4. **Initialize Kafka Topic**

```Bash
docker-compose exec kafka kafka-topics --create --topic task_topic --bootstrap-server localhost:9092
```

## Testing the Flow
- Open Swagger UI at http://localhost:8000/docs.
- POST a new task.
- Watch the logs:
```Bash
# Follow the api, relay, worker, and consumer.
docker-compose logs -f api relay worker consumer watcher
```
- Check Kubernetes for your spawned job:
```Bash
kubectl get jobs
kubectl logs -l job-name=task-<id>
```

## Reliability Features
- At-least-once delivery: Guaranteed by the Outbox pattern.
- Type-Safe Parsing: Consumer utilizes ast.literal_eval fallbacks for inconsistent JSON serialization.
- Network Resilience: Worker uses IfNotPresent pull policies and host.docker.internal to bridge Docker-to-K8s networking.
