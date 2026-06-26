"""
Módulo de gestión Multi-Tenant
Maneja creación, validación y gestión de tenants
"""
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import uuid

from app.models.tenant import Tenant, TenantStatus, SubscriptionPlan
from app.models.user import User
from app.database import TenantDatabase, create_tenant_tables


class TenantManager:
    """Gestor de tenants"""

    @staticmethod
    def create_tenant(
        db: Session,
        name: str,
        email: str,
        password: str,
        subscription_plan: SubscriptionPlan = SubscriptionPlan.STANDARD,
        trial_days: int = 30
    ) -> Tuple[Tenant, User]:
        """
        Crea un nuevo tenant con su usuario administrador

        Args:
            db: Sesión de base de datos
            name: Nombre de la empresa/organización
            email: Email del administrador
            password: Contraseña del administrador
            subscription_plan: Plan de suscripción
            trial_days: Días de prueba

        Returns:
            Tupla (Tenant, User) creados

        Raises:
            ValueError: Si el email ya existe
        """
        # Verificar que no exista email
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            raise ValueError(f"Ya existe un usuario con el email {email}")

        # Calcular fechas
        now = datetime.now()
        trial_end = now + timedelta(days=trial_days)

        # Definir límites según plan
        plan_limits = {
            SubscriptionPlan.BASIC: 1000,
            SubscriptionPlan.STANDARD: 4000,
            SubscriptionPlan.PREMIUM: 10000,
            SubscriptionPlan.CUSTOM: 4000  # Por defecto
        }
        max_consultations = plan_limits.get(subscription_plan, 4000)

        # Crear tenant
        tenant_id = str(uuid.uuid4())
        tenant = Tenant(
            id=tenant_id,
            name=name,
            email=email,
            status=TenantStatus.TRIAL if trial_days > 0 else TenantStatus.ACTIVE,
            subscription_plan=subscription_plan,
            max_consultations_per_month=max_consultations,
            subscription_start=now,
            trial_end=trial_end,
            current_month_consultations=0,
            last_month_reset=now
        )

        db.add(tenant)
        db.flush()  # Flush para obtener el tenant sin commitear aún

        # Crear schema en PostgreSQL
        if not TenantDatabase.create_tenant_schema(tenant_id):
            db.rollback()
            raise ValueError("Error creando schema de base de datos")

        # Crear tablas en el schema
        if not create_tenant_tables(tenant_id):
            TenantDatabase.drop_tenant_schema(tenant_id)
            db.rollback()
            raise ValueError("Error creando tablas del tenant")

        # Crear usuario administrador
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            tenant_id=tenant_id,
            email=email,
            full_name=name,
            is_active=True,
            is_super_admin=False
        )

        # Establecer contraseña (hasheada)
        user.set_password(password)

        db.add(user)
        db.commit()

        return tenant, user

    @staticmethod
    def get_tenant(db: Session, tenant_id: str) -> Optional[Tenant]:
        """
        Obtiene un tenant por ID

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant

        Returns:
            Tenant o None
        """
        return db.query(Tenant).filter(Tenant.id == tenant_id).first()

    @staticmethod
    def list_tenants(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status: Optional[TenantStatus] = None
    ) -> list[Tenant]:
        """
        Lista todos los tenants con paginación

        Args:
            db: Sesión de base de datos
            skip: Cantidad a saltar
            limit: Cantidad máxima a retornar
            status: Filtrar por estado (opcional)

        Returns:
            Lista de tenants
        """
        query = db.query(Tenant)

        if status:
            query = query.filter(Tenant.status == status)

        return query.offset(skip).limit(limit).all()

    @staticmethod
    def update_tenant(
        db: Session,
        tenant_id: str,
        **updates
    ) -> Optional[Tenant]:
        """
        Actualiza un tenant

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant
            **updates: Campos a actualizar

        Returns:
            Tenant actualizado o None
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return None

        # Actualizar campos permitidos
        allowed_fields = {
            'name', 'email', 'phone', 'status',
            'subscription_plan', 'subscription_end', 'max_consultations_per_month'
        }

        for field, value in updates.items():
            if field in allowed_fields and hasattr(tenant, field):
                setattr(tenant, field, value)

        db.commit()
        db.refresh(tenant)

        return tenant

    @staticmethod
    def suspend_tenant(db: Session, tenant_id: str) -> bool:
        """
        Suspende un tenant

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant

        Returns:
            True si se suspendió correctamente
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return False

        tenant.status = TenantStatus.SUSPENDED
        db.commit()

        return True

    @staticmethod
    def activate_tenant(db: Session, tenant_id: str) -> bool:
        """
        Activa un tenant

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant

        Returns:
            True si se activó correctamente
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return False

        tenant.status = TenantStatus.ACTIVE
        db.commit()

        return True

    @staticmethod
    def delete_tenant(db: Session, tenant_id: str, delete_schema: bool = True) -> bool:
        """
        Elimina un tenant (CUIDADO - irreversible)

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant
            delete_schema: Si True, también elimina el schema de BD

        Returns:
            True si se eliminó correctamente
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return False

        # Eliminar usuario asociado
        db.query(User).filter(User.tenant_id == tenant_id).delete()

        # Eliminar tenant
        db.delete(tenant)
        db.commit()

        # Eliminar schema si se solicita
        if delete_schema:
            TenantDatabase.drop_tenant_schema(tenant_id)

        return True

    @staticmethod
    def check_monthly_limit(db: Session, tenant_id: str) -> Dict[str, Any]:
        """
        Verifica si un tenant ha alcanzado su límite mensual

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant

        Returns:
            Diccionario con información de límites
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return {"error": "Tenant no encontrado"}

        # Verificar si hay que resetear (nuevo mes)
        now = datetime.now()
        if tenant.last_month_reset:
            # Si el último reset fue en un mes diferente
            if now.month != tenant.last_month_reset.month or now.year != tenant.last_month_reset.year:
                tenant.reset_monthly_counter()
                db.commit()

        return {
            "tenant_id": tenant_id,
            "max_consultations": tenant.max_consultations_per_month,
            "current_consultations": tenant.current_month_consultations,
            "remaining": tenant.max_consultations_per_month - tenant.current_month_consultations,
            "can_consult": tenant.can_make_consultation(),
            "percentage_used": (tenant.current_month_consultations / tenant.max_consultations_per_month * 100)
            if tenant.max_consultations_per_month > 0 else 0
        }

    @staticmethod
    def increment_consultation_count(db: Session, tenant_id: str, count: int = 1) -> bool:
        """
        Incrementa el contador de consultas de un tenant

        Args:
            db: Sesión de base de datos
            tenant_id: ID del tenant
            count: Cantidad a incrementar

        Returns:
            True si se incrementó correctamente
        """
        tenant = TenantManager.get_tenant(db, tenant_id)
        if not tenant:
            return False

        tenant.increment_consultation_count(count)
        db.commit()

        return True

    @staticmethod
    def reserve_consultations(db: Session, tenant_id: str, count: int) -> bool:
        """Atomically reserve quota before a consultation is queued."""
        if count <= 0:
            return False

        TenantManager.check_monthly_limit(db, tenant_id)
        updated = db.query(Tenant).filter(
            Tenant.id == tenant_id,
            Tenant.current_month_consultations + count <= Tenant.max_consultations_per_month
        ).update(
            {Tenant.current_month_consultations: Tenant.current_month_consultations + count},
            synchronize_session=False
        )
        db.commit()
        return updated == 1

    @staticmethod
    def release_consultations(db: Session, tenant_id: str, count: int) -> None:
        """Release quota when queueing a new consultation fails."""
        if count <= 0:
            return

        tenant = TenantManager.get_tenant(db, tenant_id)
        if tenant:
            tenant.current_month_consultations = max(
                0, tenant.current_month_consultations - count
            )
            db.commit()
