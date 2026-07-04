from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "永泰文书管理系统"
    debug: bool = True

    # MySQL
    mysql_host: str = "10.7.219.67"
    mysql_port: int = 3306
    mysql_user: str = "paper_user"
    mysql_password: str = "UserPassword123!"
    mysql_db: str = "yongtai_docs"
    mysql_pool_size: int = 50
    mysql_max_overflow: int = 100

    # JWT
    jwt_secret_key: str = "yongtai_docs_jwt_secret_change_me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Snowflake
    snowflake_worker_id: int = 0

    # File upload
    upload_dir: str = "static/uploads"
    max_upload_size_mb: int = 50

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:5000"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
