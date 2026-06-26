"""
Modelo ConsultationResult - Almacenado en schema de cada tenant
Representa el resultado de consultar un número individual
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class ConsultationResult(Base):
    """
    Modelo ConsultationResult (schema de cada tenant)
    Resultado individual de consultar un número
    """
    __tablename__ = "results"
    # NOTA: No especificamos schema aquí porque se crea dinámicamente por tenant

    # Primary key
    id = Column(String, primary_key=True, index=True)  # UUID

    # Foreign key a Consultation
    consultation_id = Column(String, ForeignKey("consultations.id"), nullable=False)

    # Número consultado
    numero_original = Column(String(20), nullable=False)  # Número como vino en el archivo
    numero_consultado = Column(String(10), nullable=False)  # Número de 10 dígitos consultado

    # Estado de la consulta
    estado = Column(String(50), nullable=False)  # EXITOSO, NO_ENCONTRADO, ERROR
    duracion = Column(String(20), nullable=True)  # Tiempo que tomó la consulta (ej: "3.5s")

    # Información obtenida
    companias = Column(Text, nullable=True)  # Nombres de compañías (separadas por ;)
    proveedor_que_atiende = Column(String(255), nullable=True)  # Proveedor principal
    ciudad = Column(String(255), nullable=True)
    estado_geo = Column(String(255), nullable=True)  # Estado geográfico
    zona = Column(String(10), nullable=True)
    nir = Column(String(50), nullable=True)
    clave_inegi = Column(String(20), nullable=True)

    # Mensajes
    mensaje = Column(Text, nullable=True)  # Mensaje de error o información adicional

    # Metadata
    fecha_consulta = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # NOTA: Relationships deshabilitadas temporalmente para evitar problemas de dependencia circular
    # consultation = relationship("Consultation", back_populates="results")

    def __repr__(self):
        return f"<Result(id={self.id}, numero={self.numero_consultado}, estado={self.estado})>"

    def is_successful(self) -> bool:
        """Verifica si la consulta fue exitosa"""
        return self.estado == "EXITOSO"

    def is_not_found(self) -> bool:
        """Verifica si no se encontró"""
        return self.estado == "NO_ENCONTRADO"

    def is_error(self) -> bool:
        """Verifica si hubo error"""
        return self.estado == "ERROR"

    def get_companies_list(self) -> list:
        """Obtiene la lista de compañías"""
        if not self.companias:
            return []
        return [c.strip() for c in self.companias.split(";") if c.strip()]

    def to_dict(self) -> dict:
        """Convierte a diccionario para exportar"""
        return {
            "numero_original": self.numero_original,
            "numero_consultado": self.numero_consultado,
            "estado": self.estado,
            "duracion": self.duracion,  # NUEVA COLUMNA
            "companias": self.companias,
            "proveedor_que_atiende": self.proveedor_que_atiende,
            "ciudad": self.ciudad,
            "estado_geo": self.estado_geo,
            "zona": self.zona,
            "nir": self.nir,
            "clave_inegi": self.clave_inegi,
            "mensaje": self.mensaje,
            "fecha_consulta": self.fecha_consulta.isoformat() if self.fecha_consulta else None
        }
