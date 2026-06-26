"""
Modelo Consultation - Almacenado en schema de cada tenant
Representa un archivo/subida de números a consultar
"""
from sqlalchemy import Column, String, DateTime, Integer, Enum as SQLEnum, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class ConsultationStatus(str, enum.Enum):
    """Estados de una consulta"""
    PENDING = "pending"  # Pendiente de procesar
    PROCESSING = "processing"  # En proceso
    COMPLETED = "completed"  # Completada
    FAILED = "failed"  # Falló
    CANCELLED = "cancelled"  # Cancelada


class Consultation(Base):
    """
    Modelo Consultation (schema de cada tenant)
    Representa una carga de números a consultar
    """
    __tablename__ = "consultations"
    # NOTA: No especificamos schema aquí porque se crea dinámicamente por tenant

    # Primary key
    id = Column(String, primary_key=True, index=True)  # UUID

    # Información del archivo
    filename = Column(String(512), nullable=False)
    original_filename = Column(String(512), nullable=False)
    file_path = Column(String(1024), nullable=False)  # Ruta al archivo subido

    # Estadísticas
    total_numbers = Column(Integer, nullable=False, default=0)
    processed_count = Column(Integer, nullable=False, default=0)
    successful_count = Column(Integer, nullable=False, default=0)
    failed_count = Column(Integer, nullable=False, default=0)

    # Estado
    status = Column(SQLEnum(ConsultationStatus), default=ConsultationStatus.PENDING, nullable=False)

    # Resultados
    results_path = Column(String(1024), nullable=True)  # Ruta al archivo de resultados
    error_message = Column(Text, nullable=True)  # Si falló, el motivo

    # Procesamiento
    celery_task_id = Column(String(255), nullable=True)  # ID de la tarea Celery
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Fechas
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Mes de referencia (para limpieza automática)
    reference_month = Column(String(7), nullable=False)  # Formato: "2024-05"

    # Meta (datos adicionales)
    meta = Column(Text, nullable=True)  # JSON string para datos adicionales

    # NOTA: Relationships deshabilitadas temporalmente para evitar problemas de dependencia circular
    # results = relationship("ConsultationResult", back_populates="consultation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Consultation(id={self.id}, filename={self.filename}, status={self.status})>"

    def get_progress_percentage(self) -> float:
        """Obtiene el porcentaje de progreso"""
        if self.total_numbers == 0:
            return 0.0
        return (self.processed_count / self.total_numbers) * 100

    def is_completed(self) -> bool:
        """Verifica si está completada"""
        return self.status == ConsultationStatus.COMPLETED

    def is_failed(self) -> bool:
        """Verifica si falló"""
        return self.status == ConsultationStatus.FAILED

    def is_processing(self) -> bool:
        """Verifica si está en proceso"""
        return self.status == ConsultationStatus.PROCESSING

    def mark_as_processing(self, task_id: str = None):
        """Marca como en proceso"""
        from datetime import datetime
        self.status = ConsultationStatus.PROCESSING
        self.started_at = datetime.now()
        if task_id:
            self.celery_task_id = task_id

    def mark_as_completed(self):
        """Marca como completada"""
        from datetime import datetime
        self.status = ConsultationStatus.COMPLETED
        self.completed_at = datetime.now()

    def mark_as_failed(self, error_message: str = None):
        """Marca como fallida"""
        from datetime import datetime
        self.status = ConsultationStatus.FAILED
        self.completed_at = datetime.now()
        if error_message:
            self.error_message = error_message

    def increment_processed(self, successful: bool = True):
        """Incrementa el contador de procesados"""
        self.processed_count += 1
        if successful:
            self.successful_count += 1
        else:
            self.failed_count += 1
