"""
Schemas para autenticación
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class LoginRequest(BaseModel):
    """Request para login"""
    email: EmailStr
    password: str = Field(..., min_length=6)


class LoginResponse(BaseModel):
    """Response para login exitoso"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    tenant_id: Optional[str] = None
    is_super_admin: bool = False


class RefreshTokenRequest(BaseModel):
    """Request para refrescar token"""
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    """Response para token refrescado"""
    access_token: str
    token_type: str = "bearer"


class CreateSuperAdminRequest(BaseModel):
    """Request para crear SuperAdmin"""
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None


class SuperAdminResponse(BaseModel):
    """Response con datos de SuperAdmin"""
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    """Request para cambiar contraseña"""
    old_password: str
    new_password: str = Field(..., min_length=6)


class ForgotPasswordRequest(BaseModel):
    """Request para recuperación de contraseña"""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Request para resetear contraseña"""
    token: str
    new_password: str = Field(..., min_length=6)
