# Distributed Task Engine

## Architecture Summary

The system workflow is:
- FastAPI receives a request, saves a TaskRecord and an OutboxEvent in a single ACID transaction.
- Relay Service (background thread/process) polls outbox table, pushes the custom JSON to Kafka.
- Celery Worker consumes from Kafka, calls the K8s API to create a Job.
- K8s Job executes the heavy lifting and updates the tasks table in PG upon completion.

## How to Run
- Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Initialize Environment: `uv sync`
- Start Infrastructure: `docker-compose up -d`
- Run FastAPI: `uv run uvicorn app.main:app --reload`
- Run Celery: `uv run celery -A app.worker worker --loglevel=info`

## Best Practices Applied
- Atomic Transactions: The Outbox pattern ensures we never lose a task even if the broker is down during the API call.
- Decoupled Execution: Using K8s Jobs means the Celery worker only manages state and triggering, avoiding memory leaks and long-held connections in the worker itself.
- Environment Parity: Using pyproject.toml and Docker ensures the dev environment matches production.
- Observability: Integrated Kafka-UI and PGAdmin for immediate debugging of the message pipeline.