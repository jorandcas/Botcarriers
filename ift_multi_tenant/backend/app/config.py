"""
ConfiguraciÃ³n centralizada del sistema
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """ConfiguraciÃ³n de la aplicaciÃ³n"""

    # Application
    APP_NAME: str = "IFT Multi-Tenant Consultation System"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development, production
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = ""  # Se lee de variable de entorno
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "ift_multi_tenant"
    POSTGRES_HOST: str = "ift-postgres"  # Nombre del servicio en Coolify
    POSTGRES_PORT: int = 5432

    # Redis
    REDIS_URL: str = ""  # Se lee de variable de entorno
    REDIS_HOST: str = "ift-redis"  # Nombre del servicio en Coolify
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # Security
    SECRET_KEY: str = "tu_clave_secreta_super_larga_y_segura_cambiala_en_produccion"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 horas
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:80", "http://localhost"]

    # Limits
    MAX_CONSULTATIONS_PER_MONTH: int = 4000
    GRACE_PERIOD_DAYS: int = 5  # DÃ­as de gracia para archivos antiguos
    MAX_FILE_SIZE_MB: int = 10  # TamaÃ±o mÃ¡ximo de archivo
    MAX_NUMBERS_PER_FILE: int = 100  # MÃ¡ximo de nÃºmeros por archivo

    # Selenium
    SELENIUM_DELAY: float = 1.5  # Segundos entre consultas
    SELENIUM_HEADLESS: bool = True
    SELENIUM_TIMEOUT: int = 30

    # File Storage
    UPLOAD_DIR: str = "uploads"
    RESULTS_DIR: str = "results"
    TEMP_DIR: str = "temp"

    # Celery
    CELERY_BROKER_URL: str = ""  # Se lee de variable de entorno
    CELERY_RESULT_BACKEND: str = ""  # Se lee de variable de entorno
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: list = ["json"]
    CELERY_TIMEZONE: str = "America/Mexico_City"
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 3600  # 1 hora por defecto

    # Email (opcional, para notificaciones)
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM: Optional[str] = "noreply@ift-consultas.com"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Obtiene la configuraciÃ³n (cached)
    """
    return Settings()


# Dependencia para FastAPI
async def get_settings_dependency() -> Settings:
    """Dependency injection para settings"""
    return get_settings()


