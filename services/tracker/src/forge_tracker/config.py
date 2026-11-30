from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    grpc_port: int = 50052
    database_url: str = "postgresql+asyncpg://tracker:tracker@localhost:5433/tracker"
    rabbitmq_url: str = "amqp://forge:forge@localhost:5672/"
    identity_grpc_address: str = "localhost:50051"
    chat_grpc_address: str = "localhost:50053"
    github_app_id: str = ""
    github_app_private_key: str = ""


def load_settings() -> Settings:
    return Settings()
