"""
Endpoints del Super Admin
Gestión completa de tenants
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.core.security import require_super_admin
from app.core.multi_tenant import TenantManager
from app.schemas.tenant import (
    CreateTenantRequest,
    UpdateTenantRequest,
    TenantResponse,
    TenantListResponse,
    TenantLimitsResponse,
    TenantSubscriptionResponse
)
from app.models.tenant import Tenant, TenantStatus
from app.models.user import User

router = APIRouter(prefix="/api/admin", tags=["Super Admin"])


@router.post("/tenants", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: CreateTenantRequest,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Crea un nuevo tenant

    - **name**: Nombre de la empresa/organización
    - **email**: Email del administrador (será usado para login)
    - **password**: Contraseña del administrador
    - **subscription_plan**: Plan de suscripción (basic, standard, premium)
    - **trial_days**: Días de prueba (default: 30)
    """
    # Verificar que las contraseñas coincidan
    if tenant_data.password != tenant_data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Las contraseñas no coinciden"
        )

    try:
        # Convertir enum string a enum del modelo
        from app.models.tenant import SubscriptionPlan
        plan_map = {
            "basic": SubscriptionPlan.BASIC,
            "standard": SubscriptionPlan.STANDARD,
            "premium": SubscriptionPlan.PREMIUM,
            "custom": SubscriptionPlan.CUSTOM
        }
        subscription_plan = plan_map[tenant_data.subscription_plan.value]

        # Crear tenant
        tenant, user = TenantManager.create_tenant(
            db=db,
            name=tenant_data.name,
            email=tenant_data.email,
            password=tenant_data.password,
            subscription_plan=subscription_plan,
            trial_days=tenant_data.trial_days
        )

        db.refresh(tenant)

        return TenantResponse(
            id=tenant.id,
            name=tenant.name,
            email=tenant.email,
            phone=tenant.phone,
            status=tenant.status,
            subscription_plan=tenant.subscription_plan,
            subscription_start=tenant.subscription_start,
            subscription_end=tenant.subscription_end,
            trial_end=tenant.trial_end,
            max_consultations_per_month=tenant.max_consultations_per_month,
            current_month_consultations=tenant.current_month_consultations,
            last_month_reset=tenant.last_month_reset,
            created_at=tenant.created_at,
            updated_at=tenant.updated_at
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creando tenant: {str(e)}"
        )


@router.get("/tenants", response_model=TenantListResponse)
async def list_tenants(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    status: Optional[TenantStatus] = None,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Lista todos los tenants con paginación

    - **page**: Número de página (default: 1)
    - **page_size**: Cantidad por página (default: 100, max: 1000)
    - **status**: Filtrar por estado (opcional)
    """
    skip = (page - 1) * page_size

    tenants = TenantManager.list_tenants(
        db=db,
        skip=skip,
        limit=page_size,
        status=status
    )

    # Obtener total
    query = db.query(Tenant)
    if status:
        query = query.filter(Tenant.status == status)
    total = query.count()

    # Convertir a response models
    tenant_responses = [
        TenantResponse(
            id=t.id,
            name=t.name,
            email=t.email,
            phone=t.phone,
            status=t.status,
            subscription_plan=t.subscription_plan,
            subscription_start=t.subscription_start,
            subscription_end=t.subscription_end,
            trial_end=t.trial_end,
            max_consultations_per_month=t.max_consultations_per_month,
            current_month_consultations=t.current_month_consultations,
            last_month_reset=t.last_month_reset,
            created_at=t.created_at,
            updated_at=t.updated_at
        )
        for t in tenants
    ]

    return TenantListResponse(
        tenants=tenant_responses,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/tenants/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Obtiene información de un tenant específico
    """
    tenant = TenantManager.get_tenant(db, tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        email=tenant.email,
        phone=tenant.phone,
        status=tenant.status,
        subscription_plan=tenant.subscription_plan,
        subscription_start=tenant.subscription_start,
        subscription_end=tenant.subscription_end,
        trial_end=tenant.trial_end,
        max_consultations_per_month=tenant.max_consultations_per_month,
        current_month_consultations=tenant.current_month_consultations,
        last_month_reset=tenant.last_month_reset,
        created_at=tenant.created_at,
        updated_at=tenant.updated_at
    )


@router.put("/tenants/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: str,
    updates: UpdateTenantRequest,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Actualiza información de un tenant

    Campos opcionales: name, email, phone, status, subscription_plan,
    subscription_end, max_consultations_per_month
    """
    # Filtrar campos None
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}

    # Convertir enums si están presentes
    if "status" in update_data and update_data["status"]:
        from app.models.tenant import TenantStatus
        status_map = {
            "active": TenantStatus.ACTIVE,
            "suspended": TenantStatus.SUSPENDED,
            "cancelled": TenantStatus.CANCELLED,
            "trial": TenantStatus.TRIAL
        }
        update_data["status"] = status_map[update_data["status"].value]

    if "subscription_plan" in update_data and update_data["subscription_plan"]:
        from app.models.tenant import SubscriptionPlan
        plan_map = {
            "basic": SubscriptionPlan.BASIC,
            "standard": SubscriptionPlan.STANDARD,
            "premium": SubscriptionPlan.PREMIUM,
            "custom": SubscriptionPlan.CUSTOM
        }
        update_data["subscription_plan"] = plan_map[update_data["subscription_plan"].value]

    tenant = TenantManager.update_tenant(db, tenant_id, **update_data)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        email=tenant.email,
        phone=tenant.phone,
        status=tenant.status,
        subscription_plan=tenant.subscription_plan,
        subscription_start=tenant.subscription_start,
        subscription_end=tenant.subscription_end,
        trial_end=tenant.trial_end,
        max_consultations_per_month=tenant.max_consultations_per_month,
        current_month_consultations=tenant.current_month_consultations,
        last_month_reset=tenant.last_month_reset,
        created_at=tenant.created_at,
        updated_at=tenant.updated_at
    )


@router.delete("/tenants/{tenant_id}")
async def delete_tenant(
    tenant_id: str,
    delete_schema: bool = Query(True, description="Eliminar también el schema de BD"),
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Elimina un tenant

    ⚠️ **CUIDADO**: Esta acción es irreversible

    - **delete_schema**: Si es True, elimina también el schema de BD con todos los datos
    """
    success = TenantManager.delete_tenant(db, tenant_id, delete_schema)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    return {"message": f"Tenant {tenant_id} eliminado correctamente"}


@router.post("/tenants/{tenant_id}/suspend")
async def suspend_tenant(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Suspende un tenant temporalmente
    """
    success = TenantManager.suspend_tenant(db, tenant_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    return {"message": f"Tenant {tenant_id} suspendido"}


@router.post("/tenants/{tenant_id}/activate")
async def activate_tenant(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Activa un tenant suspendido
    """
    success = TenantManager.activate_tenant(db, tenant_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    return {"message": f"Tenant {tenant_id} activado"}


@router.get("/tenants/{tenant_id}/limits", response_model=TenantLimitsResponse)
async def get_tenant_limits(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Obtiene información de límites de consultas de un tenant
    """
    limits = TenantManager.check_monthly_limit(db, tenant_id)

    if "error" in limits:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=limits["error"]
        )

    return TenantLimitsResponse(**limits)


@router.get("/tenants/{tenant_id}/subscription", response_model=TenantSubscriptionResponse)
async def get_tenant_subscription(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Obtiene información detallada de suscripción de un tenant
    """
    tenant = TenantManager.get_tenant(db, tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    # Calcular días hasta expiración
    from datetime import datetime
    days_until_expiry = None
    if tenant.subscription_end:
        days_until_expiry = (tenant.subscription_end - datetime.now()).days

    # Obtener límites
    limits_data = TenantManager.check_monthly_limit(db, tenant_id)
    limits = TenantLimitsResponse(**limits_data)

    return TenantSubscriptionResponse(
        tenant_id=tenant.id,
        name=tenant.name,
        status=tenant.status,
        subscription_plan=tenant.subscription_plan,
        subscription_start=tenant.subscription_start,
        subscription_end=tenant.subscription_end,
        trial_end=tenant.trial_end,
        days_until_expiry=days_until_expiry,
        is_active=tenant.is_active(),
        limits=limits
    )


@router.post("/tenants/{tenant_id}/reset-monthly")
async def reset_monthly_counter(
    tenant_id: str,
    current_admin = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Resetea el contador mensual de consultas de un tenant

    (Normalmente es automático, pero puede forzarse manualmente)
    """
    tenant = TenantManager.get_tenant(db, tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    tenant.reset_monthly_counter()
    db.commit()

    return {"message": f"Contador mensual reseteado para tenant {tenant_id}"}
