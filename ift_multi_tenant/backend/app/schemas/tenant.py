"""
Schemas para tenants
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class TenantStatusEnum(str, Enum):
    """Estados de tenant para API"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"
    TRIAL = "trial"


class SubscriptionPlanEnum(str, Enum):
    """Planes de suscripción para API"""
    BASIC = "basic"
    STANDARD = "standard"
    PREMIUM = "premium"
    CUSTOM = "custom"


class CreateTenantRequest(BaseModel):
    """Request para crear tenant"""
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=6)
    confirm_password: str = Field(..., min_length=6)
    subscription_plan: SubscriptionPlanEnum = SubscriptionPlanEnum.STANDARD
    trial_days: Optional[int] = Field(30, ge=0, le=90)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Mi Empresa SA",
                "email": "admin@miempresa.com",
                "password": "SecurePass123",
                "confirm_password": "SecurePass123",
                "subscription_plan": "standard",
                "trial_days": 30
            }
        }


class UpdateTenantRequest(BaseModel):
    """Request para actualizar tenant"""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    status: Optional[TenantStatusEnum] = None
    subscription_plan: Optional[SubscriptionPlanEnum] = None
    subscription_end: Optional[datetime] = None
    max_consultations_per_month: Optional[int] = Field(None, ge=0)


class TenantResponse(BaseModel):
    """Response con datos de tenant"""
    id: str
    name: str
    email: str
    phone: Optional[str] = None
    status: TenantStatusEnum
    subscription_plan: SubscriptionPlanEnum
    subscription_start: datetime
    subscription_end: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    max_consultations_per_month: int
    current_month_consultations: int
    last_month_reset: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TenantListResponse(BaseModel):
    """Response para lista de tenants"""
    tenants: list[TenantResponse]
    total: int
    page: int
    page_size: int


class TenantLimitsResponse(BaseModel):
    """Response con información de límites del tenant"""
    tenant_id: str
    max_consultations: int
    current_consultations: int
    remaining: int
    can_consult: bool
    percentage_used: float


class TenantSubscriptionResponse(BaseModel):
    """Response con información de suscripción"""
    tenant_id: str
    name: str
    status: TenantStatusEnum
    subscription_plan: SubscriptionPlanEnum
    subscription_start: datetime
    subscription_end: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    days_until_expiry: Optional[int] = None
    is_active: bool
    limits: TenantLimitsResponse
