# Distributed Task Engine (Python/FastAPI/Celery/K8s)

A production-grade asynchronous task execution system utilizing the **Transactional Outbox Pattern** to ensure message reliability and **Kubernetes Jobs** for isolated, scalable task execution.

## Architecture
1. **FastAPI**: Ingests requests and writes to `tasks` and `outbox` tables in a single transaction.
2. **Relay Service**: Polls `outbox` and publishes to **Kafka**.
3. **Celery Worker**: Consumes Kafka messages and invokes the **Kubernetes API**.
4. **K8s Job Pool**: Executes the business logic in dedicated pods.
5. **PostgreSQL**: Stores final task results and status.

## Project Structure
- `app/`: Python backend logic (FastAPI, Celery, Models).
- `k8s/`: Kubernetes manifests for deployment.
- `docker-compose.yml`: Local infrastructure (PostgreSQL, Kafka, PGAdmin, Kafka-UI).
- `pyproject.toml`: Dependency management via `uv`.

## Setup & Execution

### 1. Infrastructure
Ensure Docker is running, then start the stack:
```bash
docker-compose up -d
```

### 2. Environment Setup
```bash
uv sync
source .venv/bin/activate
```

### 3. Running the App
Start the API:
```bash
uv run uvicorn app.main:app --reload
```

Start the Celery Worker:
```bash
uv run celery -A app.worker.celery_app worker --loglevel=info
```

### 4. Monitoring

- PGAdmin: http://localhost:5050 (Credentials: admin@example.com / admin)
- Kafka UI: http://localhost:8080

## Execution Steps (Containerized)

1. **Build and Start Everything**:
   ```bash
   docker-compose up --build
    ```

2.  **Verify Services**:
```text
API: curl http://localhost:8000/docs

Kafka Monitoring: http://localhost:8080

Postgres Logs: Check docker-compose logs postgres to ensure tables are initialized.
```

3. **Test the Flow**:

```text
Send a POST request to the API.

Watch the relay container logs move the event to Kafka.

Watch the worker container logs trigger the K8s Job dispatch.
```

### Pro-Tip for your K8s Environment:
When running the `worker` inside Docker/K8s, ensure the `KUBECONFIG` is handled. Locally, the Docker container won't have your host's `~/.kube/config` unless you mount it as a volume:

```yaml
# Add this to the 'worker' service in docker-compose for local K8s testing
volumes:
  - ~/.kube/config:/root/.kube/config
```



This is a comprehensive architecture overview for your **Distributed Task Engine** that you can drop directly into your `README.md`. It explains the flow from the API down to the Kubernetes Job execution.

---

## 🏗️ System Architecture

This project implements a high-scale, reliable task execution engine using the **Transactional Outbox Pattern**. This ensures that tasks are never lost, even if the message broker (Kafka) or the worker service experiences downtime.

### 🧩 Core Components

1.  **FastAPI (Producer):** Receives HTTP requests, creates a `TaskRecord` in the primary database, and stores a corresponding `OutboxEvent` in the same transaction.
2.  **PostgreSQL:** Acts as the source of truth for task states and the event outbox.
3.  **Relay (Poller):** A lightweight service that polls the `outbox` table and publishes events to Kafka, ensuring "at-least-once" delivery.
4.  **Apache Kafka:** The distributed backbone for event streaming and decoupling the ingestion layer from the execution layer.
5.  **Consumer (Bridge):** Subscribes to Kafka topics and dispatches work to the Celery task queue.
6.  **Redis:** Acts as the message broker for Celery.
7.  **Celery Worker:** Executes the core logic and interacts with the **Kubernetes API** to spawn ephemeral processing jobs.



### 🔄 Request Flow

1.  **Ingestion:** A client sends a `POST /tasks/` request to the API.
2.  **Persistence:** The API writes the task to the `tasks` table and the event to the `outbox` table in a **single atomic transaction**.
3.  **Relay:** The Relay service detects the new entry, sends it to the `task_topic` in Kafka, and marks the outbox entry as `processed` in the DB.
4.  **Streaming:** Kafka holds the message until the Consumer is ready.
5.  **Dispatch:** The Consumer reads the Kafka message, deserializes the JSON, and calls the Celery task (`.delay()`).
6.  **Execution:** The Celery Worker picks up the task from Redis, authenticates with the Kubernetes cluster using a `kubeconfig`, and creates a `BatchV1/Job`.
7.  **Processing:** A Kubernetes Pod is spun up to handle the specific compute-intensive task.

### 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Language** | Python 3.11 |
| **Web Framework** | FastAPI / Uvicorn |
| **Database** | PostgreSQL |
| **ORM** | SQLAlchemy |
| **Stream Processing** | Apache Kafka |
| **Task Queue** | Celery + Redis |
| **Orchestration** | Kubernetes (Batch/V1 Jobs) |
| **Containerization** | Docker + Docker Compose |

### 🚀 Reliability Features

* **Atomic Transactions:** Prevents "ghost tasks" by ensuring the database and the intent-to-publish are updated simultaneously.
* **Decoupled Scaling:** Each component (API, Relay, Consumer, Worker) can be scaled independently based on load.
* **Fault Tolerance:** If Kafka goes down, the Relay waits. If the Worker goes down, Kafka buffers the messages. No data is lost.

---

### One final sanity check for your local setup:
Before you commit this to your repo, make sure your **Worker** has the volume mount in your `docker-compose.yml` so it can actually talk to your K8s cluster:

```yaml
  worker:
    volumes:
      - ~/.kube:/root/.kube:ro
```

Now that the architecture is documented and the "string vs dict" bug is squashed, you have a production-grade pattern ready for scaling! How's the first K8s Job looking in `kubectl get jobs`?