"""
Middleware de seguridad y dependencias para FastAPI
Maneja autenticación, autorización y contexto de tenant
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.auth import verify_token_and_get_user
from app.models.user import User
from app.models.super_admin import SuperAdmin
from app.models.tenant import Tenant

# Esquema de autenticación Bearer
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User | SuperAdmin:
    """
    Dependencia para obtener el usuario actual del token

    Returns:
        Usuario (User o SuperAdmin) autenticado

    Raises:
        HTTPException: Si el token es inválido o el usuario no existe
    """
    token = credentials.credentials

    # Verificar token y obtener IDs
    try:
        user_id, tenant_id = verify_token_and_get_user(token)
    except HTTPException:
        raise

    # Buscar usuario (puede ser User normal o SuperAdmin)
    # Primero intentar como SuperAdmin
    super_admin = db.query(SuperAdmin).filter(SuperAdmin.id == user_id).first()
    if super_admin:
        if not super_admin.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="SuperAdmin inactivo"
            )
        return super_admin

    # Si no es SuperAdmin, buscar como User normal
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )

    return user


async def get_current_tenant(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Optional[Tenant]:
    """
    Obtiene el tenant actual del usuario (si es un usuario normal)

    Args:
        current_user: Usuario autenticado

    Returns:
        Tenant o None (si es SuperAdmin)

    Raises:
        HTTPException: Si el tenant no existe o está inactivo
    """
    # Si es SuperAdmin, no tiene tenant
    if isinstance(current_user, SuperAdmin) or (isinstance(current_user, User) and current_user.is_super_admin):
        return None

    # Buscar tenant del usuario
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant no encontrado"
        )

    # Verificar que esté activo
    if not tenant.is_active():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant inactivo o suscripción vencida"
        )

    return tenant


async def require_super_admin(
    current_user: User = Depends(get_current_user)
) -> SuperAdmin:
    """
    Dependencia que requiere SuperAdmin

    Returns:
        SuperAdmin autenticado

    Raises:
        HTTPException: Si el usuario no es SuperAdmin
    """
    is_super = isinstance(current_user, SuperAdmin) or (isinstance(current_user, User) and current_user.is_super_admin)
    if not is_super:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren permisos de SuperAdmin"
        )
    return current_user


async def require_tenant_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependencia que requiere usuario de tenant (no SuperAdmin)

    Returns:
        User de tenant autenticado

    Raises:
        HTTPException: Si el usuario es SuperAdmin
    """
    is_super = isinstance(current_user, SuperAdmin) or (isinstance(current_user, User) and current_user.is_super_admin)
    if is_super:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Los SuperAdmin no pueden acceder a recursos de tenant"
        )
    return current_user


class TenantContext:
    """
    Contexto del tenant actual para inyectar en las peticiones
    """

    def __init__(self, tenant_id: str, user_id: str):
        self.tenant_id = tenant_id
        self.user_id = user_id


def get_tenant_context(
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant)
) -> TenantContext:
    """
    Obtiene el contexto del tenant actual

    Returns:
        TenantContext con tenant_id y user_id

    Raises:
        HTTPException: Si no hay contexto de tenant
    """
    is_super = isinstance(current_user, SuperAdmin) or (isinstance(current_user, User) and current_user.is_super_admin)
    if is_super:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Los SuperAdmin no tienen contexto de tenant"
        )

    return TenantContext(
        tenant_id=current_tenant.id,
        user_id=current_user.id
    )
