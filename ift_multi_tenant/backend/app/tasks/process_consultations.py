"""
Tarea Celery para procesar consultas de números
"""
from celery import Task
from typing import Dict, Any
import logging
import traceback

from app.tasks.celery_app import celery_app
from app.utils.selenium_worker_v3 import SeleniumIFTWorker, procesar_archivo_resultados  # USANDO VERSIÓN ULTRA OPTIMIZADA
from app.database import TenantDatabase
from app.models.consultation import Consultation, ConsultationStatus
from app.config import get_settings
from app.utils.numbers import normalize_phone_number

settings = get_settings()
logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name='app.tasks.process_consultations.process_consultation_task')
def process_consultation_task(self, consultation_id: str, tenant_id: str) -> Dict[str, Any]:
    """
    Procesa una consulta de números IFT

    Args:
        consultation_id: ID de la consulta
        tenant_id: ID del tenant

    Returns:
        Diccionario con resultados
    """
    logger.info(f"Procesando consulta {consultation_id} para tenant {tenant_id}")

    try:
        # Obtener información de la consulta
        with TenantDatabase.get_tenant_session(tenant_id) as tenant_db:
            consultation = tenant_db.query(Consultation)\
                .filter(Consultation.id == consultation_id)\
                .first()

            if not consultation:
                logger.error(f"Consulta {consultation_id} no encontrada")
                return {"status": "error", "message": "Consulta no encontrada"}

            if consultation.is_completed():
                logger.info(f"Consulta {consultation_id} ya completada; omitiendo tarea duplicada")
                return {"status": "success", "message": "Consulta ya completada"}

            # Marcar como procesando
            consultation.mark_as_processing(task_id=self.request.id)
            tenant_db.commit()

            # Leer números del archivo
            import pandas as pd

            try:
                # Detectar formato del archivo
                if consultation.file_path.endswith('.csv'):
                    df = pd.read_csv(consultation.file_path, encoding='utf-8-sig')
                else:
                    df = pd.read_excel(consultation.file_path)

                # Buscar columna con números
                number_columns = ['numero', 'telefono', 'phone', 'number', 'msisdn']
                column = None
                for col in number_columns:
                    if col in df.columns:
                        column = col
                        break

                if column is None:
                    column = df.columns[0]

                # Extraer números (filtrando encabezados y valores inválidos)
                numeros_originales = []

                # Filtrar: eliminar valores que sean nombres de columnas comunes
                column_names_to_skip = ['numero', 'telefono', 'phone', 'number', 'msisdn', 'tel', 'celular', 'movil']

                for value in df[column].dropna():
                    number_str = str(value).strip()

                    # Skip si es un nombre de columna
                    if number_str.lower() in column_names_to_skip:
                        logger.debug(f"⏭ Saltando nombre de columna: {number_str}")
                        continue

                    # Extraer solo dígitos
                    digits = ''.join(c for c in number_str if c.isdigit())

                    # Validar que tenga al menos 10 dígitos
                    if len(digits) >= 10:
                        number = digits[-10:]
                        numeros_originales.append(number_str)  # Guardar original
                    else:
                        logger.debug(f"⏭ Saltando valor inválido (menos de 10 dígitos): {number_str}")

                numeros = [normalize_phone_number(n) for n in numeros_originales]

                logger.info(f"📊 Total de números válidos encontrados: {len(numeros)}")

            except Exception as e:
                raise ValueError(f"Error leyendo archivo: {str(e)}")

            # Inicializar worker Selenium
            worker = SeleniumIFTWorker(
                headless=settings.SELENIUM_HEADLESS,
                delay=settings.SELENIUM_DELAY
            )

            if not worker.inicializar_driver():
                raise Exception("Error inicializando Selenium")

            if not worker.cargar_pagina():
                raise Exception("Error cargando página IFT")

            # Procesar números
            resultados = []
            exitosos = 0
            fallidos = 0

            try:
                for idx, numero in enumerate(numeros, 1):
                    logger.info(f"[{idx}/{len(numeros)}] Consultando: {numero}")

                    resultado = worker.consultar_numero(numero)

                    if resultado:
                        resultados.append(resultado)

                        # SOLO contar como exitoso si tiene proveedor
                        if resultado.get('proveedor_que_atiende'):
                            exitosos += 1
                            logger.info(f"  ✓ EXITOSO CON PROVEEDOR: {resultado.get('proveedor_que_atiende')}")
                        else:
                            # Tiene estado EXITOSO pero sin proveedor
                            logger.warning(f"  ⚠ Estado EXITOSO pero sin proveedor")
                            fallidos += 1
                    else:
                        # No encontrado
                        resultados.append({
                            'numero_consultado': numero,
                            'companias': None,
                            'proveedor_que_atiende': None,
                            'estado': 'NO_ENCONTRADO',
                            'duracion': 'N/A',
                            'mensaje': 'No se encontraron resultados',
                            'fecha_consulta': None
                        })
                        fallidos += 1

                    # Cada intento cuenta como procesado, incluso si termina en error.
                    with TenantDatabase.get_tenant_session(tenant_id) as tenant_db2:
                        consultation_db = tenant_db2.query(Consultation)\
                            .filter(Consultation.id == consultation_id)\
                            .first()
                        if consultation_db:
                            consultation_db.processed_count = idx
                            consultation_db.successful_count = exitosos
                            consultation_db.failed_count = fallidos
                            tenant_db2.commit()

            finally:
                worker.cerrar()

            # Generar archivo de resultados
            results_path = procesar_archivo_resultados(
                consultation.file_path,
                numeros_originales,
                resultados
            )

            # Guardar resultados en BD
            with TenantDatabase.get_tenant_session(tenant_id) as tenant_db:
                consultation = tenant_db.query(Consultation)\
                    .filter(Consultation.id == consultation_id)\
                    .first()

                if consultation:
                    consultation.processed_count = len(numeros)
                    consultation.successful_count = exitosos
                    consultation.failed_count = fallidos
                    consultation.results_path = results_path
                    consultation.mark_as_completed()
                    tenant_db.commit()

                    # Guardar resultados individuales
                    from app.models.consultation_result import ConsultationResult
                    from datetime import datetime

                    for i, (numero_original, resultado) in enumerate(zip(numeros_originales, resultados)):
                        result = ConsultationResult(
                            id=f"result_{consultation_id}_{i}",
                            consultation_id=consultation_id,
                            numero_original=numero_original,
                            numero_consultado=resultado.get('numero_consultado'),
                            estado=resultado.get('estado', 'NO_ENCONTRADO'),
                            duracion=resultado.get('duracion'),  # NUEVA COLUMNA
                            companias=resultado.get('companias'),
                            proveedor_que_atiende=resultado.get('proveedor_que_atiende'),
                            ciudad=resultado.get('ciudad'),
                            estado_geo=resultado.get('estado_geo'),
                            zona=resultado.get('zona'),
                            nir=resultado.get('nir'),
                            clave_inegi=resultado.get('clave_inegi'),
                            mensaje=resultado.get('mensaje'),
                            fecha_consulta=datetime.fromisoformat(resultado['fecha_consulta']) if resultado.get('fecha_consulta') else datetime.now()
                        )
                        tenant_db.add(result)

                    tenant_db.commit()

            logger.info(f"Consulta {consultation_id} completada: {exitosos} exitosos, {fallidos} fallidos")

            return {
                "status": "success",
                "consultation_id": consultation_id,
                "total": len(numeros),
                "successful": exitosos,
                "failed": fallidos,
                "results_path": results_path
            }

    except Exception as e:
        logger.error(f"Error procesando consulta {consultation_id}: {str(e)}")
        logger.error(traceback.format_exc())

        # Marcar como fallida
        try:
            with TenantDatabase.get_tenant_session(tenant_id) as tenant_db:
                consultation = tenant_db.query(Consultation)\
                    .filter(Consultation.id == consultation_id)\
                    .first()
                if consultation:
                    consultation.mark_as_failed(str(e))
                    tenant_db.commit()
        except:
            pass

        return {
            "status": "error",
            "consultation_id": consultation_id,
            "message": str(e)
        }


@celery_app.task(bind=True, name='app.tasks.process_consultations.reprocess_consultation_task')
def reprocess_consultation_task(self, consultation_id: str, tenant_id: str) -> Dict[str, Any]:
    """
    Reprocesa una consulta (reintentar los números fallidos)

    Args:
        consultation_id: ID de la consulta
        tenant_id: ID del tenant

    Returns:
        Diccionario con resultados
    """
    logger.info(f"Reprocesando consulta {consultation_id} para tenant {tenant_id}")

    try:
        with TenantDatabase.get_tenant_session(tenant_id) as tenant_db:
            from app.models.consultation_result import ConsultationResult

            consultation = tenant_db.query(Consultation)\
                .filter(Consultation.id == consultation_id)\
                .first()

            if not consultation:
                return {"status": "error", "message": "Consulta no encontrada"}

            # Reprocesar exclusivamente números que aún no tienen operador.
            from sqlalchemy import and_, func, or_
            failed_results = tenant_db.query(ConsultationResult)\
                .filter(ConsultationResult.consultation_id == consultation_id)\
                .filter(
                    or_(
                        ConsultationResult.proveedor_que_atiende.is_(None),
                        func.trim(ConsultationResult.proveedor_que_atiende) == ""
                    )
                )\
                .all()

            if not failed_results:
                return {"status": "success", "message": "No hay resultados fallidos para reintentar", "reprocessed": 0}

            logger.info(f"Reprocesando {len(failed_results)} números fallidos")

            # Reprocesar con Selenium
            worker = SeleniumIFTWorker(
                headless=settings.SELENIUM_HEADLESS,
                delay=settings.SELENIUM_DELAY
            )

            if not worker.inicializar_driver():
                raise Exception("Error inicializando Selenium")

            if not worker.cargar_pagina():
                raise Exception("Error cargando página IFT")

            # Actualizar estado
            consultation.status = ConsultationStatus.PROCESSING
            tenant_db.commit()

            base_processed_count = max(0, consultation.total_numbers - len(failed_results))

            try:
                for idx, result in enumerate(failed_results, 1):
                    nuevo_resultado = worker.consultar_numero(result.numero_consultado)

                    if nuevo_resultado:
                        result.estado = nuevo_resultado.get('estado', 'EXITOSO')
                        result.duracion = nuevo_resultado.get('duracion')  # NUEVO CAMPO
                        result.companias = nuevo_resultado.get('companias')
                        result.proveedor_que_atiende = nuevo_resultado.get('proveedor_que_atiende')
                        result.ciudad = nuevo_resultado.get('ciudad')
                        result.estado_geo = nuevo_resultado.get('estado_geo')
                        result.zona = nuevo_resultado.get('zona')
                        result.nir = nuevo_resultado.get('nir')
                        result.clave_inegi = nuevo_resultado.get('clave_inegi')
                        result.mensaje = nuevo_resultado.get('mensaje')
                        if nuevo_resultado.get('fecha_consulta'):
                            from datetime import datetime
                            result.fecha_consulta = datetime.fromisoformat(nuevo_resultado['fecha_consulta'])

                    tenant_db.flush()
                    current_successful_count = tenant_db.query(ConsultationResult)\
                        .filter(ConsultationResult.consultation_id == consultation_id)\
                        .filter(
                            and_(
                                ConsultationResult.proveedor_que_atiende.is_not(None),
                                func.trim(ConsultationResult.proveedor_que_atiende) != ""
                            )
                        )\
                        .count()
                    consultation.processed_count = base_processed_count + idx
                    consultation.successful_count = current_successful_count
                    consultation.failed_count = consultation.total_numbers - current_successful_count
                    tenant_db.commit()

            finally:
                worker.cerrar()

            # Recalcular estadísticas
            successful_count = tenant_db.query(ConsultationResult)\
                .filter(ConsultationResult.consultation_id == consultation_id)\
                .filter(
                    and_(
                        ConsultationResult.proveedor_que_atiende.is_not(None),
                        func.trim(ConsultationResult.proveedor_que_atiende) != ""
                    )
                )\
                .count()

            failed_count = tenant_db.query(ConsultationResult)\
                .filter(ConsultationResult.consultation_id == consultation_id)\
                .filter(
                    or_(
                        ConsultationResult.proveedor_que_atiende.is_(None),
                        func.trim(ConsultationResult.proveedor_que_atiende) == ""
                    )
                )\
                .count()

            consultation.successful_count = successful_count
            consultation.failed_count = failed_count
            consultation.processed_count = successful_count + failed_count

            # Marcar como completado
            consultation.mark_as_completed()
            tenant_db.commit()

            return {
                "status": "success",
                "consultation_id": consultation_id,
                "reprocessed": len(failed_results),
                "successful_count": successful_count,
                "failed_count": failed_count
            }

    except Exception as e:
        logger.error(f"Error reprocesando consulta {consultation_id}: {str(e)}")

        try:
            with TenantDatabase.get_tenant_session(tenant_id) as tenant_db:
                consultation = tenant_db.query(Consultation)\
                    .filter(Consultation.id == consultation_id)\
                    .first()
                if consultation:
                    consultation.status = ConsultationStatus.COMPLETED
                    consultation.error_message = str(e)
                    tenant_db.commit()
        except Exception:
            logger.exception("No se pudo restaurar el estado tras fallar el reproceso")

        return {
            "status": "error",
            "consultation_id": consultation_id,
            "message": str(e)
        }
