"""
Modelo Tenant - Almacenado en schema public
"""
from sqlalchemy import Column, String, DateTime, Integer, Enum as SQLEnum, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class TenantStatus(str, enum.Enum):
    """Estados de un tenant"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"
    TRIAL = "trial"


class SubscriptionPlan(str, enum.Enum):
    """Planes de suscripción"""
    BASIC = "basic"  # 1000 consultas/mes
    STANDARD = "standard"  # 4000 consultas/mes
    PREMIUM = "premium"  # 10000 consultas/mes
    CUSTOM = "custom"


class Tenant(Base):
    """
    Modelo Tenant (schema public)
    Representa una organización/empresa que usa el sistema
    """
    __tablename__ = "tenants"
    __table_args__ = {"schema": "public"}

    # Primary key
    id = Column(String, primary_key=True, index=True)  # UUID o ID custom

    # Información básica
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    phone = Column(String(50), nullable=True)

    # Estado
    status = Column(SQLEnum(TenantStatus), default=TenantStatus.ACTIVE, nullable=False)

    # Suscripción
    subscription_plan = Column(SQLEnum(SubscriptionPlan), default=SubscriptionPlan.STANDARD)
    max_consultations_per_month = Column(Integer, default=4000)  # Límite configurable

    # Fechas
    subscription_start = Column(DateTime(timezone=True), nullable=False)
    subscription_end = Column(DateTime(timezone=True), nullable=True)
    trial_end = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Límites de uso (mes actual)
    current_month_consultations = Column(Integer, default=0)  # Consultas este mes
    last_month_reset = Column(DateTime(timezone=True), nullable=True)  # Último reset mensual

    # Meta (datos adicionales)
    meta = Column(String(1000), nullable=True)  # JSON string para datos adicionales

    # NOTA: Relationships deshabilitadas para evitar problemas de dependencia circular en Celery
    # users = relationship("app.models.user.User", back_populates="tenant")

    def __repr__(self):
        return f"<Tenant(id={self.id}, name={self.name}, email={self.email})>"

    def get_monthly_limit(self) -> int:
        """Obtiene el límite mensual de consultas según el plan"""
        return self.max_consultations_per_month

    def can_make_consultation(self) -> bool:
        """Verifica si puede hacer más consultas este mes"""
        return self.current_month_consultations < self.max_consultations_per_month

    def is_active(self) -> bool:
        """Verifica si el tenant está activo"""
        if self.status not in (TenantStatus.ACTIVE, TenantStatus.TRIAL):
            return False

        # Verificar suscripción
        if self.subscription_end:
            from datetime import datetime
            if datetime.now(self.subscription_end.tzinfo) > self.subscription_end:
                return False

        if self.status == TenantStatus.TRIAL and self.trial_end:
            from datetime import datetime
            if datetime.now(self.trial_end.tzinfo) > self.trial_end:
                return False

        return True

    def increment_consultation_count(self, count: int = 1):
        """Incrementa el contador de consultas del mes"""
        self.current_month_consultations += count

    def reset_monthly_counter(self):
        """Resetea el contador mensual (inicio de mes)"""
        from datetime import datetime
        self.current_month_consultations = 0
        self.last_month_reset = datetime.now(self.subscription_end.tzinfo) if self.subscription_end else datetime.now()
