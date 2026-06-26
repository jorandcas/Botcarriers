"""
Tareas Celery para limpieza automática
"""
from datetime import datetime, timedelta
import os
import logging

from app.tasks.celery_app import celery_app
from app.database import SessionLocal, TenantDatabase
from app.models.tenant import Tenant
from app.models.consultation import Consultation
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


@celery_app.task(name='app.tasks.cleanup.cleanup_old_files_task')
def cleanup_old_files_task():
    """
    Limpia archivos antiguos de consultas

    Política:
    - Los archivos del mes anterior se mantienen 5 días
    - Después de 5 días se eliminan
    - Solo se conservan estadísticas agregadas
    """
    logger.info("Iniciando limpieza de archivos antiguos...")

    try:
        db = SessionLocal()

        # Obtener todos los tenants
        tenants = db.query(Tenant).filter(Tenant.status.in_(["active", "trial"])).all()

        files_deleted = 0
        consultations_cleaned = 0

        for tenant in tenants:
            try:
                with TenantDatabase.get_tenant_session(tenant.id) as tenant_db:
                    # Calcular fecha límite (5 días después del inicio del mes actual)
                    now = datetime.now()
                    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                    grace_period_end = current_month_start + timedelta(days=settings.GRACE_PERIOD_DAYS)

                    if now < grace_period_end:
                        continue

                    # Buscar consultas de meses anteriores
                    old_consultations = tenant_db.query(Consultation)\
                        .filter(
                            Consultation.created_at < current_month_start,
                            Consultation.status == "completed"
                        )\
                        .all()

                    for consultation in old_consultations:
                        # Eliminar archivo de resultados si existe
                        if consultation.results_path and os.path.exists(consultation.results_path):
                            try:
                                os.remove(consultation.results_path)
                                logger.info(f"Archivo eliminado: {consultation.results_path}")
                                files_deleted += 1
                            except Exception as e:
                                logger.error(f"Error eliminando archivo {consultation.results_path}: {e}")

                        # Eliminar archivo subido si existe
                        if consultation.file_path and os.path.exists(consultation.file_path):
                            try:
                                os.remove(consultation.file_path)
                                logger.info(f"Archivo eliminado: {consultation.file_path}")
                                files_deleted += 1
                            except Exception as e:
                                logger.error(f"Error eliminando archivo {consultation.file_path}: {e}")

                        # Actualizar consultation (limpiar paths)
                        consultation.results_path = None
                        consultation.file_path = ""
                        consultations_cleaned += 1

                    tenant_db.commit()

            except Exception as e:
                logger.error(f"Error limpiando tenant {tenant.id}: {e}")

        logger.info(f"Limpieza completada: {files_deleted} archivos eliminados, {consultations_cleaned} consultas limpiadas")

        return {
            "status": "success",
            "files_deleted": files_deleted,
            "consultations_cleaned": consultations_cleaned
        }

    except Exception as e:
        logger.error(f"Error en cleanup task: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
    finally:
        if "db" in locals():
            db.close()


@celery_app.task(name='app.tasks.cleanup.reset_monthly_counters_task')
def reset_monthly_counters_task():
    """
    Resetea los contadores mensuales de todos los tenants

    Se ejecuta automáticamente el primer día de cada mes
    """
    logger.info("Iniciando reseteo de contadores mensuales...")

    try:
        db = SessionLocal()

        # Obtener todos los tenants activos
        tenants = db.query(Tenant).filter(Tenant.status.in_(["active", "trial"])).all()

        reset_count = 0

        for tenant in tenants:
            try:
                # Verificar si es necesario resetear (nuevo mes)
                now = datetime.now()

                if tenant.last_month_reset:
                    # Si el último reset fue en un mes diferente
                    if now.month != tenant.last_month_reset.month or now.year != tenant.last_month_reset.year:
                        tenant.reset_monthly_counter()
                        reset_count += 1
                        logger.info(f"Contador reseteado para tenant {tenant.id} ({tenant.name})")

                db.commit()

            except Exception as e:
                logger.error(f"Error reseteando tenant {tenant.id}: {e}")

        logger.info(f"Reseteo completado: {reset_count} tenants actualizados")

        return {
            "status": "success",
            "tenants_reset": reset_count
        }

    except Exception as e:
        logger.error(f"Error en reset task: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
    finally:
        if "db" in locals():
            db.close()


@celery_app.task(name='app.tasks.cleanup.check_subscriptions_task')
def check_subscriptions_task():
    """
    Verifica suscripciones vencidas y suspende tenants

    Se ejecuta diariamente
    """
    logger.info("Verificando suscripciones...")

    try:
        db = SessionLocal()

        # Buscar tenants con suscripción vencida
        from app.models.tenant import TenantStatus
        from sqlalchemy import and_, or_

        now = datetime.now()

        # Suspender tenants con suscripción vencida
        expired_tenants = db.query(Tenant)\
            .filter(or_(
                and_(
                    Tenant.status == TenantStatus.ACTIVE,
                    Tenant.subscription_end.is_not(None),
                    Tenant.subscription_end < now
                ),
                and_(
                    Tenant.status == TenantStatus.TRIAL,
                    Tenant.trial_end.is_not(None),
                    Tenant.trial_end < now
                )
            ))\
            .all()

        suspended_count = 0

        for tenant in expired_tenants:
            try:
                # Verificar si está en período de prueba
                if tenant.trial_end and tenant.trial_end > now:
                    logger.info(f"Tenant {tenant.id} ({tenant.name}) aún en período de prueba")
                    continue

                # Suspender tenant
                tenant.status = TenantStatus.SUSPENDED
                suspended_count += 1
                logger.info(f"Tenant {tenant.id} ({tenant.name}) suspendido por suscripción vencida")

            except Exception as e:
                logger.error(f"Error suspendiendo tenant {tenant.id}: {e}")

        db.commit()

        logger.info(f"Verificación completada: {suspended_count} tenants suspendidos")

        return {
            "status": "success",
            "suspended_count": suspended_count
        }

    except Exception as e:
        logger.error(f"Error en check subscriptions: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
    finally:
        if "db" in locals():
            db.close()


@celery_app.task(name='app.tasks.cleanup.cleanup_temp_files_task')
def cleanup_temp_files_task():
    """
    Limpia archivos temporales

    Se ejecuta cada hora
    """
    logger.info("Limpiando archivos temporales...")

    try:
        temp_dir = settings.TEMP_DIR

        if not os.path.exists(temp_dir):
            return {"status": "success", "cleaned": 0}

        # Archivos temporales mayores a 1 hora
        now = datetime.now()
        one_hour_ago = now - timedelta(hours=1)

        cleaned = 0

        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)

            try:
                # Verificar fecha de modificación
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))

                if file_mtime < one_hour_ago:
                    os.remove(file_path)
                    cleaned += 1
                    logger.info(f"Archivo temporal eliminado: {filename}")

            except Exception as e:
                logger.error(f"Error eliminando {filename}: {e}")

        logger.info(f"Limpieza de temporales completada: {cleaned} archivos eliminados")

        return {
            "status": "success",
            "cleaned": cleaned
        }

    except Exception as e:
        logger.error(f"Error en cleanup temp: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
