"""
Modelo User - Almacenado en schema public
Representa al usuario administrador de un tenant
"""
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    """
    Modelo User (schema public)
    Cada tenant tiene 1 usuario administrador
    """
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    # Primary key
    id = Column(String, primary_key=True, index=True)  # UUID

    # Foreign key a Tenant
    tenant_id = Column(String, ForeignKey("public.tenants.id"), nullable=False)

    # Información de autenticación
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)  # bcrypt hash

    # Información personal
    full_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)

    # Estado
    is_active = Column(Boolean, default=True)
    is_super_admin = Column(Boolean, default=False)  # Super admin (no pertenece a tenant)

    # Fechas
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Meta (datos adicionales)
    meta = Column(String(1000), nullable=True)  # JSON string para datos adicionales

    # NOTA: Relationship deshabilitada para evitar problemas de dependencia circular en Celery
    # tenant = relationship("app.models.tenant.Tenant", back_populates="users")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, tenant_id={self.tenant_id})>"

    def verify_password(self, plain_password: str) -> bool:
        """Verifica si la contraseña es correcta"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.verify(plain_password, self.password_hash)

    def set_password(self, plain_password: str) -> str:
        """Establece la contraseña (hasheada)"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.password_hash = pwd_context.hash(plain_password)
        return self.password_hash
