from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    calendar_provider: str = "mock"
    database_url: str = "sqlite+aiosqlite:///./meeting_optimizer.db"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/auth/callback"
    secret_key: str = "dev-secret-key-change-in-production"

    # Quantum solver settings
    quantum_shots: int = 1000
    qaa_duration_ns: int = 4000
    qaoa_layers: int = 2

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
