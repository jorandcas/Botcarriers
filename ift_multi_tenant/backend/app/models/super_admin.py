"""
Modelo SuperAdmin - Almacenado en schema public
Super administrador del sistema (puede crear tenants)
"""
from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.sql import func
from app.database import Base


class SuperAdmin(Base):
    """
    Modelo SuperAdmin (schema public)
    Tiene acceso total al sistema para gestionar tenants
    """
    __tablename__ = "super_admins"
    __table_args__ = {"schema": "public"}

    # Primary key
    id = Column(String, primary_key=True, index=True)  # UUID

    # Información de autenticación
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)  # bcrypt hash

    # Información personal
    full_name = Column(String(255), nullable=True)

    # Estado
    is_active = Column(Boolean, default=True)

    # Permisos
    can_create_tenants = Column(Boolean, default=True)
    can_delete_tenants = Column(Boolean, default=True)
    can_view_all_tenants = Column(Boolean, default=True)

    # Fechas
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Meta (datos adicionales)
    meta = Column(String(1000), nullable=True)  # JSON string para datos adicionales

    def __repr__(self):
        return f"<SuperAdmin(id={self.id}, email={self.email})>"

    def verify_password(self, plain_password: str) -> bool:
        """Verifica si la contraseña es correcta"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.verify(plain_password, self.password_hash)

    def set_password(self, plain_password: str):
        """Establece la contraseña (hasheada)"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.password_hash = pwd_context.hash(plain_password)
