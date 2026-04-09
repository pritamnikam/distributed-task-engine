from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Core Application Settings
    DATABASE_URL: str
    CELERY_BROKER_URL: str
    KAFKA_BOOTSTRAP_SERVERS: str
    K8S_NAMESPACE: str = "default"
    EXECUTOR_IMAGE: str = "alpine:3.19" # Fixed version is better for stability
    
    # Optional: If you want to use the result backend we discussed earlier
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"

    # Pydantic Configuration
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding='utf-8',
        # It allows KUBECONFIG and other system vars to exist without crashing the app
        extra="ignore" 
    )

settings = Settings()