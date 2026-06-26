"""
Schemas para consultas y resultados
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class ConsultationStatusEnum(str, Enum):
    """Estados de consulta para API"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class UploadFileRequest(BaseModel):
    """Request para subir archivo (metadata)"""
    filename: str
    total_numbers: int


class ConsultationResponse(BaseModel):
    """Response con datos de consulta"""
    id: str
    filename: str
    original_filename: str
    total_numbers: int
    processed_count: int
    successful_count: int
    failed_count: int
    status: ConsultationStatusEnum
    results_path: Optional[str] = None
    error_message: Optional[str] = None
    celery_task_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    reference_month: str
    progress_percentage: float

    class Config:
        from_attributes = True


class ConsultationListResponse(BaseModel):
    """Response para lista de consultas"""
    consultations: list[ConsultationResponse]
    total: int
    page: int
    page_size: int


class ResultResponse(BaseModel):
    """Response con resultado individual"""
    id: str
    consultation_id: str
    numero_original: str
    numero_consultado: str
    estado: str
    companias: Optional[str] = None
    proveedor_que_atiende: Optional[str] = None
    ciudad: Optional[str] = None
    estado_geo: Optional[str] = None
    zona: Optional[str] = None
    nir: Optional[str] = None
    clave_inegi: Optional[str] = None
    mensaje: Optional[str] = None
    fecha_consulta: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class ResultListResponse(BaseModel):
    """Response para lista de resultados"""
    results: list[ResultResponse]
    total: int
    consultation_id: str
    page: int
    page_size: int


class ConsultationStatsResponse(BaseModel):
    """Response con estadísticas de consulta"""
    consultation_id: str
    total_numbers: int
    processed_count: int
    successful_count: int
    failed_count: int
    progress_percentage: float
    status: ConsultationStatusEnum
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None


class DashboardResponse(BaseModel):
    """Response con datos del dashboard del tenant"""
    tenant_id: str
    tenant_name: str
    subscription_status: str
    monthly_limit: int
    monthly_used: int
    monthly_remaining: int
    monthly_percentage: float
    total_consultations: int
    recent_consultations: list[ConsultationResponse]
