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

- PGAdmin: http://localhost:5050 (Credentials: admin@google.com / admin)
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