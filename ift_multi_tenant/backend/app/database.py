"""
Configuración de base de datos PostgreSQL con soporte multi-tenant
Cada tenant tiene su propio schema en la misma base de datos
"""
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator, Optional
import logging
import re

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Crear engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base para modelos
Base = declarative_base()


class TenantDatabase:
    """
    Gestor de base de datos multi-tenant
    Maneja la creación y cambio de schemas por tenant
    """

    @staticmethod
    def schema_name(tenant_id: str) -> str:
        """Return a validated schema name for a UUID tenant id."""
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", tenant_id):
            raise ValueError("ID de tenant invalido")
        return f"tenant_{tenant_id.replace('-', '_')}"

    @staticmethod
    def create_tenant_schema(tenant_id: str) -> bool:
        """
        Crea un nuevo schema para un tenant
        """
        try:
            # Nombre del schema: tenant_<id> (reemplazar guiones con guiones bajos)
            schema_name = TenantDatabase.schema_name(tenant_id)

            with engine.connect() as conn:
                # Crear schema
                conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))
                conn.commit()

            logger.info(f"Schema creado: {schema_name}")
            return True

        except Exception as e:
            logger.error(f"Error creando schema para tenant {tenant_id}: {e}")
            return False

    @staticmethod
    def drop_tenant_schema(tenant_id: str) -> bool:
        """
        Elimina el schema de un tenant (CUIDADO - irreversible)
        """
        try:
            schema_name = TenantDatabase.schema_name(tenant_id)

            with engine.connect() as conn:
                # Eliminar schema con CASCADE (borra todos los objetos)
                conn.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))
                conn.commit()

            logger.warning(f"Schema eliminado: {schema_name}")
            return True

        except Exception as e:
            logger.error(f"Error eliminando schema para tenant {tenant_id}: {e}")
            return False

    @staticmethod
    def tenant_exists(tenant_id: str) -> bool:
        """
        Verifica si existe el schema de un tenant
        """
        try:
            schema_name = TenantDatabase.schema_name(tenant_id)

            with engine.connect() as conn:
                result = conn.execute(
                    text("SELECT 1 FROM information_schema.schemata WHERE schema_name = :schema"),
                    {"schema": schema_name}
                )
                return result.first() is not None

        except Exception as e:
            logger.error(f"Error verificando tenant {tenant_id}: {e}")
            return False

    @staticmethod
    @contextmanager
    def get_tenant_session(tenant_id: str) -> Generator[Session, None, None]:
        """
        Context manager que crea una sesión conectada al schema del tenant

        Ejemplo:
            with TenantDatabase.get_tenant_session(tenant_id) as session:
                results = session.query(Result).all()
        """
        schema_name = TenantDatabase.schema_name(tenant_id)

        # Verificar que existe el schema
        if not TenantDatabase.tenant_exists(tenant_id):
            raise ValueError(f"Tenant {tenant_id} no existe")

        # Crear engine temporal con el schema del tenant
        tenant_engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_size=1,
            max_overflow=0,
            connect_args={"options": f"-c search_path={schema_name}"}
        )

        TenantSession = sessionmaker(bind=tenant_engine)
        session = TenantSession()

        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Error en sesión de tenant {tenant_id}: {e}")
            raise
        finally:
            session.close()
            tenant_engine.dispose()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency para obtener sesión de base de datos (schema public)
    Para usar en endpoints FastAPI
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Inicializa la base de datos
    Crea el schema public si no existe y ejecuta migraciones
    """
    try:
        # Crear tablas en schema public
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.super_admin import SuperAdmin

        Base.metadata.create_all(bind=engine)

        logger.info("Base de datos inicializada correctamente")
        return True

    except Exception as e:
        logger.error(f"Error inicializando base de datos: {e}")
        return False


def create_tenant_tables(tenant_id: str) -> bool:
    """
    Crea las tablas en el schema de un tenant
    """
    try:
        schema_name = TenantDatabase.schema_name(tenant_id)

        # Importar modelos del tenant
        from app.models.consultation import Consultation
        from app.models.consultation_result import ConsultationResult

        engine_with_schema = create_engine(settings.DATABASE_URL)
        translated_engine = engine_with_schema.execution_options(
            schema_translate_map={None: schema_name}
        )
        Base.metadata.create_all(
            bind=translated_engine,
            tables=[Consultation.__table__, ConsultationResult.__table__]
        )

        engine_with_schema.dispose()

        logger.info(f"Tablas creadas para tenant: {tenant_id}")
        return True

    except Exception as e:
        logger.error(f"Error creando tablas para tenant {tenant_id}: {e}")
        return False


def get_tenant_db_session(tenant_id: str) -> Session:
    """
    Obtiene una sesión de base de datos para un tenant específico
    Wrapper simplificado
    """
    schema_name = TenantDatabase.schema_name(tenant_id)

    if not TenantDatabase.tenant_exists(tenant_id):
        raise ValueError(f"Tenant {tenant_id} no existe")

    tenant_engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
        connect_args={"options": f"-c search_path={schema_name}"}
    )

    TenantSession = sessionmaker(bind=tenant_engine)
    session = TenantSession()

    return session
