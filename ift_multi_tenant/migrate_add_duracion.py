"""
Migración: Agregar columna 'duracion' a tablas results de todos los tenants
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuración de conexión a PostgreSQL
DB_HOST = "localhost"
DB_PORT = 5433  # Nota: PostgreSQL mapeado al puerto 5433 en Docker
DB_NAME = "ift_multi_tenant"
DB_USER = "ift_admin"
DB_PASSWORD = "secure_password"  # Cambiar si es diferente

def run_migration():
    """Ejecuta la migración para agregar columna duración"""

    try:
        # Conectar a PostgreSQL
        logger.info(f"🔌 Conectando a PostgreSQL en {DB_HOST}:{DB_PORT}...")

        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)

        cursor = conn.cursor()

        # Obtener todos los schemas de tenants
        logger.info("📋 Obteniendo lista de tenants...")

        cursor.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name LIKE 'tenant_%'
            ORDER BY schema_name;
        """)

        tenant_schemas = [row[0] for row in cursor.fetchall()]

        logger.info(f"🏢 Encontrados {len(tenant_schemas)} tenants")

        if not tenant_schemas:
            logger.warning("⚠️ No se encontraron schemas de tenants")

        # Para cada tenant, agregar la columna si no existe
        for schema in tenant_schemas:
            logger.info(f"🔄 Procesando schema: {schema}")

            try:
                # Verificar si la columna ya existe
                cursor.execute(f"""
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = '{schema}'
                    AND table_name = 'results'
                    AND column_name = 'duracion';
                """)

                if cursor.fetchone():
                    logger.info(f"   ✅ Columna 'duracion' ya existe en {schema}.results")
                    continue

                # Agregar columna
                logger.info(f"   ➕ Agregando columna 'duracion' a {schema}.results...")

                cursor.execute(f"""
                    ALTER TABLE {schema}.results
                    ADD COLUMN duracion VARCHAR(20);
                """)

                logger.info(f"   ✅ Columna agregada exitosamente")

            except Exception as e:
                logger.error(f"   ❌ Error procesando {schema}: {e}")

        # Cerrar conexión
        cursor.close()
        conn.close()

        logger.info("✅ Migración completada exitosamente")
        logger.info("=" * 60)
        logger.info("📝 Próximos pasos:")
        logger.info("1. Reiniciar el worker de Celery:")
        logger.info("   cd ift_multi_tenant && docker-compose restart celery_worker")
        logger.info("2. Probar con una nueva consulta")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"❌ Error fatal: {e}")
        raise


if __name__ == "__main__":
    run_migration()
