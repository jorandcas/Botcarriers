"""
Endpoints para Tenants
Dashboard, información de suscripción
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db, get_tenant_db_session
from app.core.security import get_current_user, get_current_tenant, require_tenant_user
from app.core.multi_tenant import TenantManager
from app.schemas.tenant import TenantSubscriptionResponse, TenantLimitsResponse
from app.schemas.consultation import DashboardResponse, ConsultationResponse
from app.models.tenant import Tenant
from app.models.user import User
from app.models.consultation import Consultation
from app.database import TenantDatabase

router = APIRouter(prefix="/api/tenant", tags=["Tenant"])


@router.get("/dashboard", response_model=DashboardResponse)
async def get_tenant_dashboard(
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """
    Obtiene el dashboard del tenant con estadísticas

    Incluye:
    - Información de suscripción
    - Límites mensuales
    - Consultas recientes
    """
    # Obtener información de límites
    limits_data = TenantManager.check_monthly_limit(db, current_tenant.id)
    limits = TenantLimitsResponse(**limits_data)

    # Obtener consultas recientes (últimas 5)
    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        recent_consultations = tenant_db.query(Consultation)\
            .order_by(Consultation.created_at.desc())\
            .limit(5)\
            .all()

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
            for c in recent_consultations
        ]

    # Total de consultas
    with TenantDatabase.get_tenant_session(current_tenant.id) as tenant_db:
        total_consultations = tenant_db.query(Consultation).count()

    return DashboardResponse(
        tenant_id=current_tenant.id,
        tenant_name=current_tenant.name,
        subscription_status=current_tenant.status.value,
        monthly_limit=limits.max_consultations,
        monthly_used=limits.current_consultations,
        monthly_remaining=limits.remaining,
        monthly_percentage=limits.percentage_used,
        total_consultations=total_consultations,
        recent_consultations=consultation_responses
    )


@router.get("/subscription", response_model=TenantSubscriptionResponse)
async def get_subscription_info(
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """
    Obtiene información detallada de suscripción

    Incluye:
    - Plan actual
    - Fechas de suscripción
    - Días hasta expiración
    - Límites de uso
    """
    from datetime import datetime

    # Calcular días hasta expiración
    days_until_expiry = None
    if current_tenant.subscription_end:
        days_until_expiry = (current_tenant.subscription_end - datetime.now()).days

    # Obtener límites
    limits_data = TenantManager.check_monthly_limit(db, current_tenant.id)
    limits = TenantLimitsResponse(**limits_data)

    return TenantSubscriptionResponse(
        tenant_id=current_tenant.id,
        name=current_tenant.name,
        status=current_tenant.status,
        subscription_plan=current_tenant.subscription_plan,
        subscription_start=current_tenant.subscription_start,
        subscription_end=current_tenant.subscription_end,
        trial_end=current_tenant.trial_end,
        days_until_expiry=days_until_expiry,
        is_active=current_tenant.is_active(),
        limits=limits
    )


@router.get("/limits", response_model=TenantLimitsResponse)
async def get_usage_limits(
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """
    Obtiene información de límites de uso del mes actual

    Retorna:
    - Máximo de consultas mensuales
    - Consultas realizadas este mes
    - Consultas restantes
    - Porcentaje usado
    """
    limits_data = TenantManager.check_monthly_limit(db, current_tenant.id)

    if "error" in limits_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=limits_data["error"]
        )

    return TenantLimitsResponse(**limits_data)


@router.get("/profile")
async def get_tenant_profile(
    current_user: User = Depends(require_tenant_user),
    current_tenant: Tenant = Depends(get_current_tenant)
):
    """
    Obtiene el perfil del tenant
    """
    return {
        "tenant_id": current_tenant.id,
        "name": current_tenant.name,
        "email": current_tenant.email,
        "phone": current_tenant.phone,
        "subscription_plan": current_tenant.subscription_plan.value,
        "created_at": current_tenant.created_at.isoformat(),
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "phone": current_user.phone
        }
    }
