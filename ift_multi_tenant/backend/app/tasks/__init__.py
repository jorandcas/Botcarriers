"""
Tareas Celery para procesamiento asíncrono
"""
# Importar tareas para que Celery las registre con autodiscover
from app.tasks.process_consultations import process_consultation_task, reprocess_consultation_task
from app.tasks.cleanup import cleanup_old_files_task, reset_monthly_counters_task

__all__ = [
    'process_consultation_task',
    'reprocess_consultation_task',
    'cleanup_old_files_task',
    'reset_monthly_counters_task'
]
