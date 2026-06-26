"""
Endpoints de Consultas
Subida de archivos, procesamiento, resultados
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional
import pandas as pd
from datetime import datetime
import uuid
import os
import logging

from app.database import get_db, get_tenant_db_session, TenantDatabase
from app.core.security import require_tenant_user, get_current_user, get_current_tenant
from app.schemas.consultation import (
    ConsultationResponse,
    ConsultationListResponse,
    ResultListResponse,
    ConsultationStatsResponse
)
from app.models.user import User
from app.models.tenant import Tenant
from app.models.consultation import Consultation, ConsultationStatus
from app.config import get_settings
from app.utils.numbers import normalize_phone_number

settings = get_settings()
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/consultations", tags=["Consultations"])


def validate_file_extension(filename: str) -> bool:
    """Valida que el archivo tenga extensión permitida"""
    allowed_extensions = {".csv", ".xlsx", ".xls"}
    return any(filename.lower().endswith(ext) for ext in allowed_extensions)


def read_numbers_from_file(file_path: str, extension: str) -> list[str]:
    """
    Lee números de un archivo CSV o Excel

    Returns:
        Lista de números (strings)
    """
    numbers = []

    try:
        if extension == ".csv":
            # Leer CSV
            df = pd.read_csv(file_path, encoding='utf-8-sig')
        else:
            # Leer Excel
            df = pd.read_excel(file_path)

        # Buscar columna 'numero' o similar
        number_columns = ['numero', 'telefono', 'phone', 'number', 'msisdn']
        column = None

        for col in number_columns:
            if col in df.columns:
                column = col
                break

        if column is None:
            # Usar primera columna
            column = df.columns[0]

        # Extraer números (filtrando nombres de columnas)
        # Lista de nombres de columnas que deben saltarse
        column_names_to_skip = ['numero', 'telefono', 'phone', 'number', 'msisdn', 'tel', 'celular', 'movil']

        for value in df[column].dropna():
            # Limpiar valor
            number_str = str(value).strip()

            # Skip si es un nombre de columna com��n
            if number_str.lower() in column_names_to_skip:
                continue

            # Extraer solo dígitos
            digits = ''.join(c for c in number_str if c.isdigit())

            if len(digits) >= 10:
                # Tomar últimos 10 dígitos
                number = digits[-10:]
                numbers.append(number)

        return numbers

    except Exception as e:
        raise ValueError(f"Error leyendo archivo: {str(e)}")


@router.post("/upload", response_model=ConsultationResponse, status_code=status.HTTP_201_CREATED)
async def upload_consultation_file(
    file: UploadFile = File(...),
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """
    Sube un archivo con números a consultar

    Acepta archivos:
    - CSV
    - Excel (.xlsx, .xls)

    El archivo debe tener una columna llamada 'numero', 'telefono' o similar
    con los números de 10 dígitos a consultar.
    """
    # Validar extensión
    if not validate_file_extension(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se aceptan archivos CSV y Excel (.csv, .xlsx, .xls)"
        )

    # Validar tamaño
    file_content = await file.read()
    file_size_mb = len(file_content) / (1024 * 1024)

    if file_size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Archivo muy grande. Máximo: {settings.MAX_FILE_SIZE_MB}MB"
        )

    # Crear directorio si no existe
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Guardar archivo temporalmente
    file_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    temp_file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{file_extension}")

    with open(temp_file_path, "wb") as f:
        f.write(file_content)

    try:
        # Leer números del archivo
        numbers = read_numbers_from_file(temp_file_path, file_extension)

        if not numbers:
            os.remove(temp_file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se encontraron números válidos en el archivo"
            )

        if len(numbers) > settings.MAX_NUMBERS_PER_FILE:
            os.remove(temp_file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Demasiados números. Máximo: {settings.MAX_NUMBERS_PER_FILE}"
            )

        # Crear registro de consulta en BD del tenant
        consultation_id = str(uuid.uuid4())
        reference_month = datetime.now().strftime("%Y-%m")

        with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
            consultation = Consultation(
                id=consultation_id,
                filename=file_id,
                original_filename=file.filename,
                file_path=temp_file_path,
                total_numbers=len(numbers),
                processed_count=0,
                successful_count=0,
                failed_count=0,
                status=ConsultationStatus.PENDING,
                reference_month=reference_month
            )

            tenant_db.add(consultation)
            tenant_db.commit()
            tenant_db.refresh(consultation)

            # Enviar tarea a Celery para procesamiento asíncrono
            from app.tasks.process_consultations import process_consultation_task
            task = process_consultation_task.delay(consultation_id, current_tenant.id)
            consultation.celery_task_id = task.id
            tenant_db.commit()

            return ConsultationResponse(
                id=consultation.id,
                filename=consultation.filename,
                original_filename=consultation.original_filename,
                total_numbers=consultation.total_numbers,
                processed_count=consultation.processed_count,
                successful_count=consultation.successful_count,
                failed_count=consultation.failed_count,
                status=consultation.status,
                results_path=consultation.results_path,
                error_message=consultation.error_message,
                celery_task_id=consultation.celery_task_id,
                started_at=consultation.started_at,
                completed_at=consultation.completed_at,
                created_at=consultation.created_at,
                updated_at=consultation.updated_at,
                reference_month=consultation.reference_month,
                progress_percentage=consultation.get_progress_percentage()
            )

    except ValueError as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando archivo: {str(e)}"
        )


@router.get("", response_model=ConsultationListResponse)
async def list_consultations(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[ConsultationStatus] = None,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Lista las consultas del tenant con paginación
    """
    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        query = tenant_db.query(Consultation)

        if status:
            query = query.filter(Consultation.status == status)

        # Ordenar por fecha descendente
        query = query.order_by(Consultation.created_at.desc())

        # Paginar
        skip = (page - 1) * page_size
        consultations = query.offset(skip).limit(page_size).all()

        # Total
        total = query.count()

        # Convertir a response
        consultation_responses = [
            ConsultationResponse(
                id=c.id,
                filename=c.filename,
                original_filename=c.original_filename,
                total_numbers=c.total_numbers,
                processed_count=c.processed_count,
                successful_count=c.successful_count,
                failed_count=c.failed_count,
                status=c.status,
                results_path=c.results_path,
                error_message=c.error_message,
                celery_task_id=c.celery_task_id,
                started_at=c.started_at,
                completed_at=c.completed_at,
                created_at=c.created_at,
                updated_at=c.updated_at,
                reference_month=c.reference_month,
                progress_percentage=c.get_progress_percentage()
            )
            for c in consultations
        ]

        return ConsultationListResponse(
            consultations=consultation_responses,
            total=total,
            page=page,
            page_size=page_size
        )


@router.get("/{consultation_id}", response_model=ConsultationResponse)
async def get_consultation(
    consultation_id: str,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Obtiene información de una consulta específica
    """
    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        consultation = tenant_db.query(Consultation)\
            .filter(Consultation.id == consultation_id)\
            .first()

        if not consultation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consulta no encontrada"
            )

        return ConsultationResponse(
            id=consultation.id,
            filename=consultation.filename,
            original_filename=consultation.original_filename,
            total_numbers=consultation.total_numbers,
            processed_count=consultation.processed_count,
            successful_count=consultation.successful_count,
            failed_count=consultation.failed_count,
            status=consultation.status,
            results_path=consultation.results_path,
            error_message=consultation.error_message,
            celery_task_id=consultation.celery_task_id,
            started_at=consultation.started_at,
            completed_at=consultation.completed_at,
            created_at=consultation.created_at,
            updated_at=consultation.updated_at,
            reference_month=consultation.reference_month,
            progress_percentage=consultation.get_progress_percentage()
        )


@router.get("/{consultation_id}/stats", response_model=ConsultationStatsResponse)
async def get_consultation_stats(
    consultation_id: str,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Obtiene estadísticas detalladas de una consulta
    """
    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        consultation = tenant_db.query(Consultation)\
            .filter(Consultation.id == consultation_id)\
            .first()

        if not consultation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consulta no encontrada"
            )

        # Calcular estimación de finalización
        estimated_completion = None
        if consultation.status == ConsultationStatus.PROCESSING:
            # Basado en velocidad promedio (1 consulta cada 7 segundos)
            remaining = consultation.total_numbers - consultation.processed_count
            seconds_remaining = remaining * 7
            from datetime import timedelta
            estimated_completion = datetime.now() + timedelta(seconds=seconds_remaining)

        return ConsultationStatsResponse(
            consultation_id=consultation.id,
            total_numbers=consultation.total_numbers,
            processed_count=consultation.processed_count,
            successful_count=consultation.successful_count,
            failed_count=consultation.failed_count,
            progress_percentage=consultation.get_progress_percentage(),
            status=consultation.status,
            started_at=consultation.started_at,
            completed_at=consultation.completed_at,
            estimated_completion=estimated_completion
        )


@router.get("/{consultation_id}/download")
async def download_results(
    consultation_id: str,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Descarga los resultados de una consulta en formato CSV

    Genera el CSV desde la base de datos (siempre actualizado)
    """
    import pandas as pd
    import os
    from datetime import datetime
    from app.models.consultation_result import ConsultationResult

    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        consultation = tenant_db.query(Consultation)\
            .filter(Consultation.id == consultation_id)\
            .first()

        if not consultation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consulta no encontrada"
            )

        if not consultation.is_completed():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La consulta aún no ha terminado de procesarse"
            )

        # Obtener resultados desde la base de datos (SIEMPRE ACTUALIZADOS)
        results = tenant_db.query(ConsultationResult)\
            .filter(ConsultationResult.consultation_id == consultation_id)\
            .all()

        logger.info(f"Generando CSV con {len(results)} resultados desde base de datos")

        # Crear DataFrame desde la base de datos
        data = []
        for result in results:
            data.append({
                'numero_original': result.numero_original,
                'numero_consultado': result.numero_consultado,
                'estado': result.estado,
                'duracion': result.duracion,
                'companias': result.companias,
                'proveedor_que_atiende': result.proveedor_que_atiende,
                'ciudad': result.ciudad,
                'estado_geo': result.estado_geo,
                'zona': result.zona,
                'nir': result.nir,
                'clave_inegi': result.clave_inegi,
                'mensaje': result.mensaje,
                'fecha_consulta': result.fecha_consulta.isoformat() if result.fecha_consulta else None
            })

        df = pd.DataFrame(data)

        # Ordenar columnas (duracion después de estado)
        cols = list(df.columns)
        if 'duracion' in cols:
            cols.remove('duracion')
            estado_idx = cols.index('estado')
            cols.insert(estado_idx + 1, 'duracion')
            df = df[cols]

        # Crear directorio temporal
        temp_dir = settings.RESULTS_DIR
        os.makedirs(temp_dir, exist_ok=True)

        # Generar nombre de archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        temp_filename = f"resultados_{current_tenant.id}_{consultation_id}_{timestamp}.csv"
        temp_path = os.path.join(temp_dir, temp_filename)

        # Guardar CSV temporal
        df.to_csv(temp_path, index=False, encoding='utf-8')

        logger.info(f"CSV generado desde base de datos: {temp_path}")

        # Retornar archivo
        filename = f"resultados_{consultation.original_filename}.csv"
        from starlette.background import BackgroundTask
        return FileResponse(
            path=temp_path,
            filename=filename,
            media_type="text/csv",
            background=BackgroundTask(os.remove, temp_path)
        )


@router.post("/{consultation_id}/reprocess", response_model=dict)
async def reprocess_failed_results(
    consultation_id: str,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Reprocesa solo los resultados fallidos de una consulta

    Dispara una tarea Celery para reprocesar únicamente los números que fallaron
    """
    from app.tasks.process_consultations import reprocess_consultation_task
    from app.models.consultation_result import ConsultationResult

    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        consultation = tenant_db.query(Consultation)\
            .filter(Consultation.id == consultation_id)\
            .first()

        if not consultation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consulta no encontrada"
            )

        if not consultation.is_completed():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La consulta aún no ha terminado de procesarse"
            )

        # Reprocesar exclusivamente números que aún no tienen operador.
        from sqlalchemy import func, or_
        failed_count = tenant_db.query(ConsultationResult)\
            .filter(ConsultationResult.consultation_id == consultation_id)\
            .filter(
                or_(
                    ConsultationResult.proveedor_que_atiende.is_(None),
                    func.trim(ConsultationResult.proveedor_que_atiende) == ""
                )
            )\
            .count()

        if failed_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No hay resultados fallidos para reprocesar"
            )

        # Marcar como procesando nuevamente
        consultation.status = ConsultationStatus.PROCESSING
        consultation.processed_count = max(0, consultation.total_numbers - failed_count)
        tenant_db.commit()

        # Disparar tarea de Celery para reprocesar
        task = reprocess_consultation_task.apply_async(
            args=[consultation_id, current_tenant.id]
        )

        return {
            "status": "success",
            "message": "Reproceso iniciado",
            "consultation_id": consultation_id,
            "reprocessed": failed_count,
            "task_id": task.id
        }


@router.get("/{consultation_id}/results", response_model=dict)
async def get_consultation_results(
    consultation_id: str,
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Obtiene los resultados individuales de una consulta

    Retorna el listado completo de números procesados con sus proveedores
    """
    from app.models.consultation_result import ConsultationResult

    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        consultation = tenant_db.query(Consultation)\
            .filter(Consultation.id == consultation_id)\
            .first()

        if not consultation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consulta no encontrada"
            )

        # Obtener todos los resultados
        results = tenant_db.query(ConsultationResult)\
            .filter(ConsultationResult.consultation_id == consultation_id)\
            .order_by(ConsultationResult.id)\
            .all()

        # Convertir a lista de diccionarios
        results_list = []
        for result in results:
            results_list.append({
                "numero_original": result.numero_original,
                "numero_consultado": result.numero_consultado,
                "estado": result.estado,
                "duracion": result.duracion,
                "proveedor_que_atiende": result.proveedor_que_atiende,
                "companias": result.companias,
                "ciudad": result.ciudad,
                "estado_geo": result.estado_geo,
                "zona": result.zona,
                "nir": result.nir,
                "clave_inegi": result.clave_inegi,
                "mensaje": result.mensaje,
                "fecha_consulta": result.fecha_consulta.isoformat() if result.fecha_consulta else None
            })

        return {
            "consultation_id": consultation_id,
            "total_numbers": consultation.total_numbers,
            "successful_count": consultation.successful_count,
            "failed_count": consultation.failed_count,
            "results": results_list
        }
