from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+psycopg2://user:password@localhost:5432/taskdb"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    K8S_NAMESPACE: str = "default"
    EXECUTOR_IMAGE: str = "alpine:latest"  # Placeholder

    class Config:
        env_file = ".env"

settings = Settings()