"""
Endpoints de autenticación
Login, logout, refrescar token
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.auth import AuthManager, create_tokens, verify_token_and_get_user
from app.core.security import get_current_user
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    CreateSuperAdminRequest,
    SuperAdminResponse
)
from app.models.user import User
from app.models.super_admin import SuperAdmin

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Endpoint de login

    Autentica usuarios (tenant admins y super admins) y retorna tokens JWT
    """
    # Buscar usuario (puede ser User o SuperAdmin)
    user = db.query(User).filter(User.email == credentials.email).first()
    is_super_admin = False

    if not user:
        # Intentar como SuperAdmin
        super_admin = db.query(SuperAdmin).filter(
            SuperAdmin.email == credentials.email
        ).first()

        if not super_admin:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email o contraseña incorrectos"
            )

        if not super_admin.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario inactivo"
            )

        # Verificar contraseña
        if not super_admin.verify_password(credentials.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email o contraseña incorrectos"
            )

        # Actualizar último login
        from datetime import datetime
        super_admin.last_login = datetime.now()
        db.commit()

        # Crear tokens
        tokens = create_tokens(super_admin.id)

        return LoginResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            user_id=super_admin.id,
            is_super_admin=True
        )

    else:
        # Es un User normal (tenant admin)
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario inactivo"
            )

        # Verificar contraseña
        if not user.verify_password(credentials.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email o contraseña incorrectos"
            )

        # Verificar que el tenant esté activo
        from app.models.tenant import Tenant
        tenant = db.query(Tenant).filter(Tenant.id == user.tenant_id).first()
        if not tenant or not tenant.is_active():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tenant inactivo o suscripción vencida"
            )

        # Actualizar último login
        from datetime import datetime
        user.last_login = datetime.now()
        db.commit()

        # Crear tokens
        tokens = create_tokens(user.id, user.tenant_id)

        return LoginResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            user_id=user.id,
            tenant_id=user.tenant_id,
            is_super_admin=False
        )


@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Refresca un token de acceso usando un token de refresco
    """
    try:
        # Decodificar token de refresco
        payload = AuthManager.decode_token(request.refresh_token)

        # Verificar que sea un token de refresco
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

        # Verificar que el usuario exista y esté activo
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            # Verificar si es SuperAdmin
            super_admin = db.query(SuperAdmin).filter(
                SuperAdmin.id == user_id
            ).first()

            if not super_admin or not super_admin.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Usuario no encontrado o inactivo"
                )
        else:
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Usuario inactivo"
                )

        # Crear nuevo access token
        tenant_id = payload.get("tenant_id")
        token_data = {"sub": user_id}
        if tenant_id:
            token_data["tenant_id"] = tenant_id

        access_token = AuthManager.create_access_token(token_data)

        return RefreshTokenResponse(
            access_token=access_token,
            token_type="bearer"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """
    Endpoint de logout (cliente debe eliminar tokens)

    En JWT sin estado, el logout se maneja del lado del cliente
    eliminando los tokens.
    """
    return {"message": "Logout exitoso. Elimina los tokens del cliente."}


@router.get("/me", response_model=SuperAdminResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Obtiene información del usuario actual
    """
    return SuperAdminResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=getattr(current_user, 'full_name', None),
        is_active=current_user.is_active,
        created_at=current_user.created_at.isoformat()
    )
