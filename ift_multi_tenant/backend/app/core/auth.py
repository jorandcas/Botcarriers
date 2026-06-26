"""
Módulo de autenticación JWT
Maneja creación, verificación y refresco de tokens
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.config import get_settings

settings = get_settings()

# Contexto para hashear contraseñas (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthManager:
    """Gestor de autenticación"""

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verifica una contraseña contra su hash

        Args:
            plain_password: Contraseña en texto plano
            hashed_password: Hash de la contraseña

        Returns:
            True si la contraseña es correcta
        """
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hashea una contraseña

        Args:
            password: Contraseña en texto plano

        Returns:
            Hash de la contraseña
        """
        return pwd_context.hash(password)

    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """
        Crea un token de acceso JWT

        Args:
            data: Datos a incluir en el token (ej: {"sub": user_id})
            expires_delta: Tiempo de expiración (opcional)

        Returns:
            Token JWT codificado
        """
        to_encode = data.copy()

        # Calcular expiración
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode.update({"exp": expire})

        # Codificar token
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt

    @staticmethod
    def create_refresh_token(data: Dict[str, Any]) -> str:
        """
        Crea un token de refresco (vivo más tiempo)

        Args:
            data: Datos a incluir en el token

        Returns:
            Token de refresco JWT
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire, "type": "refresh"})

        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """
        Decodifica y verifica un token JWT

        Args:
            token: Token JWT

        Returns:
            Payload del token

        Raises:
            HTTPException: Si el token es inválido o ha expirado
        """
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            return payload
        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido o expirado",
                headers={"WWW-Authenticate": "Bearer"},
            )

    @staticmethod
    def get_user_id_from_token(token: str) -> str:
        """
        Obtiene el user_id de un token

        Args:
            token: Token JWT

        Returns:
            ID del usuario

        Raises:
            HTTPException: Si el token es inválido
        """
        payload = AuthManager.decode_token(token)
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido: falta user_id",
            )
        return user_id

    @staticmethod
    def get_tenant_id_from_token(token: str) -> Optional[str]:
        """
        Obtiene el tenant_id de un token (si existe)

        Args:
            token: Token JWT

        Returns:
            ID del tenant o None
        """
        payload = AuthManager.decode_token(token)
        return payload.get("tenant_id")


def create_tokens(user_id: str, tenant_id: Optional[str] = None) -> Dict[str, str]:
    """
    Crea tokens de acceso y refresco para un usuario

    Args:
        user_id: ID del usuario
        tenant_id: ID del tenant (opcional)

    Returns:
        Diccionario con access_token y refresh_token
    """
    # Datos del token
    token_data = {"sub": user_id}
    if tenant_id:
        token_data["tenant_id"] = tenant_id

    # Crear tokens
    access_token = AuthManager.create_access_token(token_data)
    refresh_token = AuthManager.create_refresh_token(token_data)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


def verify_token_and_get_user(token: str) -> tuple[str, Optional[str]]:
    """
    Verifica un token y retorna user_id y tenant_id

    Args:
        token: Token JWT

    Returns:
        Tupla (user_id, tenant_id)

    Raises:
        HTTPException: Si el token es inválido
    """
    user_id = AuthManager.get_user_id_from_token(token)
    tenant_id = AuthManager.get_tenant_id_from_token(token)
    return user_id, tenant_id
