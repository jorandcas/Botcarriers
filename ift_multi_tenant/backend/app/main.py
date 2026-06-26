"""
Aplicación principal FastAPI
Integra todos los endpoints y configuración
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
import os

from app.config import get_settings
from app.database import init_db
from app.api import auth, admin, tenant, consultations

# Configurar logging
logging.basicConfig(
    level=get_settings().LOG_LEVEL,
    format=get_settings().LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Configuración
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager para startup/shutdown
    """
    if settings.ENVIRONMENT == "production" and settings.SECRET_KEY.startswith("tu_clave"):
        raise RuntimeError("SECRET_KEY insegura: configura una clave aleatoria antes de iniciar")

    # Startup
    logger.info("Iniciando aplicación...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Database: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
    logger.info(f"Redis: {settings.REDIS_HOST}:{settings.REDIS_PORT}")

    # Inicializar base de datos
    if not init_db():
        raise RuntimeError("No fue posible inicializar la base de datos")
    logger.info("Base de datos inicializada correctamente")

    yield

    # Shutdown
    logger.info("Cerrando aplicación...")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Sistema multi-tenant para consultas de numeración IFT",
    lifespan=lifespan,
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None
)


# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check
@app.get("/health")
async def health_check():
    """Endpoint de health check"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT
    }


# Info
@app.get("/info")
async def app_info():
    """Información de la aplicación"""
    return {
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "max_consultations_per_month": settings.MAX_CONSULTATIONS_PER_MONTH,
        "grace_period_days": settings.GRACE_PERIOD_DAYS,
        "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
        "max_numbers_per_file": settings.MAX_NUMBERS_PER_FILE
    }


# Registrar routers
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(tenant.router)
app.include_router(consultations.router)


# Montar archivos estáticos del frontend
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'frontend')
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
else:
    logger.warning(f"No se encontró el directorio frontend en {frontend_path}")


# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request, exc: ValueError):
    """Maneja errores de valor"""
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)}
    )


@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Maneja errores 404"""
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=404,
        content={"detail": "Recurso no encontrado"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Maneja errores 500"""
    logger.error(f"Error interno: {exc}")
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor"}
    )


# Startup event (adicional al lifespan)
@app.on_event("startup")
async def startup_event():
    """Eventos de startup"""
    logger.info("API FastAPI iniciada")


# Shutdown event (adicional al lifespan)
@app.on_event("shutdown")
async def shutdown_event():
    """Eventos de shutdown"""
    logger.info("API FastAPI cerrada")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
