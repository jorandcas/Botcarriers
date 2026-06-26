"""
Configuración de Celery para procesamiento asíncrono
"""
from celery import Celery
from app.config import get_settings

settings = get_settings()

# Crear aplicación Celery
celery_app = Celery(
    "ift_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Configuración
celery_app.conf.update(
    task_serializer=settings.CELERY_TASK_SERIALIZER,
    result_serializer=settings.CELERY_RESULT_SERIALIZER,
    accept_content=settings.CELERY_ACCEPT_CONTENT,
    timezone=settings.CELERY_TIMEZONE,
    task_track_started=settings.CELERY_TASK_TRACK_STARTED,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    # Configuración de reintentos
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
    worker_prefetch_multiplier=1,
    # Resultados
    result_expires=3600,  # 1 hora
    # Tareas programadas (Beat)
    beat_schedule={
        'cleanup-old-files': {
            'task': 'app.tasks.cleanup.cleanup_old_files_task',
            'schedule': 3600,  # Cada hora
        },
        'reset-monthly-counters': {
            'task': 'app.tasks.cleanup.reset_monthly_counters_task',
            'schedule': 86400,  # Cada día
        },
        'check-subscriptions': {
            'task': 'app.tasks.cleanup.check_subscriptions_task',
            'schedule': 86400,
        },
    }
)

# Auto-descubrimiento de tareas
celery_app.autodiscover_tasks(['app.tasks'])

# Logger
import logging
logger = logging.getLogger(__name__)


@celery_app.task(bind=True)
def debug_task(self):
    """Task de prueba para debugging"""
    print(f"Request: {self.request!r}")
    return "Debug task executed successfully"
