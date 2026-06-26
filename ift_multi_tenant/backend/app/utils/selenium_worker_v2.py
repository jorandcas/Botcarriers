"""
Worker de Selenium MEJORADO para procesar números
Versión optimizada con mayor estabilidad y recuperación de errores
"""
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
import signal
import threading

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    SessionNotCreatedException
)

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class TimeoutException(Exception):
    """Excepción personalizada para timeout global"""
    pass


def timeout_handler(signum, frame):
    """Handler para timeout global"""
    raise TimeoutException("Timeout global de la consulta")


class SeleniumIFTWorker:
    """Worker de Selenium MEJORADO para consultar números IFT"""

    URL = "https://sns.ift.org.mx:8081/sns-frontend/consulta-numeracion/numeracion-geografica.xhtml"

    def __init__(self, headless: bool = True, delay: float = 1.5):
        """
        Inicializar el worker

        Args:
            headless: Si True, ejecuta en modo headless
            delay: Segundos entre consultas
        """
        self.delay = delay
        self.headless = headless
        self.driver = None
        self.wait = None
        self.consultas_realizadas = 0  # Contador de consultas exitosas
        self.max_consultas_por_sesion = 50  # Reiniciar driver cada N consultas

    def inicializar_driver(self) -> bool:
        """Inicializar Chrome Driver con configuración optimizada"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless=new')  # Nuevo headless mode

            # Optimizaciones para contenedores
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--disable-software-rasterizer')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-infobars')
            chrome_options.add_argument('--disable-notifications')
            chrome_options.add_argument('--disable-popup-blocking')

            # Memoria y rendimiento
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--shm-use-permanent-instance')
            chrome_options.add_argument('--memory-pressure-off')

            # Ventana
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--start-maximized')

            # User agent
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

            # Deshabilitar logging excesivo de Chrome
            chrome_options.add_argument('--log-level=3')
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            # Usar Selenium Manager (incluido en Selenium 4)
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 60)

            # Set page load timeout
            self.driver.set_page_load_timeout(45)

            logger.info("✅ Driver de Selenium inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"❌ Error al inicializar el driver: {e}")
            return False

    def health_check(self) -> bool:
        """
        Verifica si el driver sigue respondiendo

        Returns:
            True si el driver está sano, False en caso contrario
        """
        try:
            if not self.driver:
                return False

            # Intentar obtener el URL actual - si falla, el driver está muerto
            current_url = self.driver.current_url
            logger.debug("✅ Health check passed")
            return True

        except WebDriverException as e:
            logger.warning(f"❌ Health check failed: {e}")
            return False
        except Exception as e:
            logger.warning(f"❌ Health check error: {e}")
            return False

    def reinicializar_driver_si_necesario(self) -> bool:
        """
        Reinicializa el driver si el health check falla

        Returns:
            True si el driver está funcional, False en caso contrario
        """
        if self.health_check():
            return True

        logger.warning("🔄 Driver no responde, reinicializando...")
        self.cerrar()
        time.sleep(2)
        return self.inicializar_driver()

    def cargar_pagina(self) -> bool:
        """Cargar la página del IFT"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(f"Cargando página: {self.URL} (intento {attempt + 1}/{max_retries})")

                self.driver.get(self.URL)

                # Esperar a que el campo principal esté presente
                self.wait.until(
                    EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
                )

                logger.info("✅ Página cargada correctamente")
                time.sleep(1)  # Esperar que JS termine de cargar
                return True

            except TimeoutException:
                logger.warning(f"⏱ Timeout cargando página (intento {attempt + 1})")
                if attempt < max_retries - 1:
                    time.sleep(3)
                    continue
                else:
                    logger.error("❌ Timeout fatal cargando página")
                    return False

            except Exception as e:
                logger.error(f"❌ Error cargando página: {e}")
                if attempt < max_retries - 1:
                    time.sleep(3)
                    continue
                else:
                    return False

        return False

    def consultar_numero(self, numero: str) -> Optional[Dict]:
        """
        Consultar un número específico con timeout global y recovery

        Args:
            numero: Número de 10 dígitos

        Returns:
            Diccionario con resultados o None
        """
        inicio = time.time()
        max_retries = 3

        for retry in range(max_retries):
            retry_start = time.time()

            try:
                # Verificar health check antes de la consulta
                if not self.reinicializar_driver_si_necesario():
                    logger.error("❌ No se pudo reinicializar el driver")
                    return None

                # Verificar si hay demasiadas consultas en esta sesión
                if self.consultas_realizadas >= self.max_consultas_por_sesion:
                    logger.info(f"🔄 Reiniciando driver después de {self.consultas_realizadas} consultas")
                    self.cerrar()
                    time.sleep(2)
                    if not self.inicializar_driver():
                        logger.error("❌ Error reinicializando driver")
                        return None
                    if not self.cargar_pagina():
                        logger.error("❌ Error recargando página")
                        return None
                    self.consultas_realizadas = 0

                logger.info(f"🔍 Consultando número: {numero} (intento {retry + 1}/{max_retries})")

                # Recargar la página para asegurar estado limpio
                if retry > 0:
                    try:
                        self.driver.refresh()
                        time.sleep(2)
                        self.wait.until(
                            EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
                        )
                    except:
                        logger.warning("⚠ Error recargando página, continuando...")

                # Esperar a que el campo esté disponible e interactuable
                from selenium.webdriver.support.ui import WebDriverWait as Wait2
                short_wait = Wait2(self.driver, 15)  # Aumentado a 15 segundos

                campo_numero = short_wait.until(
                    EC.element_to_be_clickable((By.ID, "FORM_myform:TXT_NationalNumber"))
                )

                # Limpiar campo antes de ingresar nuevo número
                campo_numero.clear()
                time.sleep(0.5)  # Aumentado de 0.3

                # Ingresar número lentamente (para evitar problemas de JS)
                for char in numero:
                    campo_numero.send_keys(char)
                    time.sleep(0.05)

                time.sleep(0.7)  # Aumentado de 0.5

                # Hacer clic en el botón de búsqueda usando JavaScript
                boton_buscar = self.driver.find_element(By.ID, "FORM_myform:BTN_publicSearch")
                self.driver.execute_script("arguments[0].click();", boton_buscar)

                # Esperar resultados con timeout más largo
                self.esperar_resultados()

                # Extraer resultados
                resultado = self.extraer_resultados(numero)

                tiempo_total = time.time() - inicio
                self.consultas_realizadas += 1

                if resultado:
                    resultado['duracion'] = f"{tiempo_total:.1f}s"
                    logger.info(f"✅ Número {numero} consultado exitosamente en {tiempo_total:.1f}s")
                    if retry > 0:
                        logger.info(f"   🔄 Éxito después de {retry} reintentos")
                else:
                    # Si no hay resultado pero no hubo error, es NO_ENCONTRADO
                    resultado = {
                        'numero_consultado': numero,
                        'companias': None,
                        'proveedor_que_atiende': None,
                        'estado': 'NO_ENCONTRADO',
                        'duracion': f"{tiempo_total:.1f}s",
                        'mensaje': 'No se encontraron resultados',
                        'fecha_consulta': datetime.now().isoformat()
                    }
                    logger.info(f"ℹ️ Número {numero} NO ENCONTRADO en {tiempo_total:.1f}s")

                # Delay entre consultas (respeto al servidor)
                time.sleep(self.delay)

                return resultado

            except TimeoutException as e:
                tiempo_fallido = time.time() - retry_start
                logger.warning(f"⏱ Timeout en intento {retry + 1} para {numero} ({tiempo_fallido:.1f}s): {str(e)}")

                if retry == max_retries - 1:
                    logger.error(f"❌ Timeout fatal para número {numero} después de {max_retries} intentos")
                    return self._crear_resultado_error(numero, "Timeout en consulta", time.time() - inicio)

                time.sleep(3)
                continue

            except WebDriverException as e:
                tiempo_fallido = time.time() - retry_start
                logger.warning(f"⚠ WebDriverException en intento {retry + 1} para {numero} ({tiempo_fallido:.1f}s): {str(e)[:100]}")

                if retry == max_retries - 1:
                    logger.error(f"❌ Error fatal para número {numero}: {e}")
                    return self._crear_resultado_error(numero, str(e), time.time() - inicio)

                # Intentar reinicializar driver
                self.cerrar()
                time.sleep(2)
                if not self.inicializar_driver():
                    return self._crear_resultado_error(numero, "No se pudo reinicializar driver", time.time() - inicio)
                if not self.cargar_pagina():
                    return self._crear_resultado_error(numero, "No se pudo recargar página", time.time() - inicio)

                time.sleep(2)
                continue

            except Exception as e:
                tiempo_fallido = time.time() - retry_start
                logger.error(f"❌ Error inesperado en intento {retry + 1} para {numero} ({tiempo_fallido:.1f}s): {e}")

                if retry == max_retries - 1:
                    return self._crear_resultado_error(numero, str(e), time.time() - inicio)

                time.sleep(2)
                continue

        return None

    def _crear_resultado_error(self, numero: str, mensaje: str, tiempo: float) -> Dict:
        """Crea un resultado de error"""
        return {
            'numero_consultado': numero,
            'companias': None,
            'proveedor_que_atiende': None,
            'estado': 'ERROR',
            'duracion': f"{tiempo:.1f}s",
            'mensaje': mensaje,
            'fecha_consulta': datetime.now().isoformat()
        }

    def esperar_resultados(self):
        """
        Espera a que los resultados aparezcan (MEJORADO)
        Timeout aumentado a 10 segundos
        """
        max_wait = 10  # Aumentado de 4 a 10
        check_interval = 0.3  # Aumentado de 0.2
        waited = 0

        while waited < max_wait:
            try:
                page_text = self.driver.find_element(By.TAG_NAME, "body").text

                if "Proveedor que atiende" in page_text or "No records found" in page_text:
                    logger.debug(f"✅ Resultados detectados en {waited:.1f}s")
                    break

                time.sleep(check_interval)
                waited += check_interval
            except Exception as e:
                logger.debug(f"⚠ Error esperando resultados: {e}")
                time.sleep(check_interval)
                waited += check_interval

        if waited >= max_wait:
            logger.warning(f"⏱ Timeout esperando resultados después de {max_wait}s")

        time.sleep(0.7)  # Aumentado de 0.5

    def extraer_resultados(self, numero: str) -> Optional[Dict]:
        """Extraer resultados de la página"""
        try:
            resultados = {
                'numero_consultado': numero,
                'companias': [],
                'ciudad': None,
                'estado_geo': None,
                'zona': None,
                'nir': None,
                'clave_inegi': None,
                'proveedor_que_atiende': None,
                'estado': 'EXITOSO',
                'mensaje': 'Consulta exitosa',
                'fecha_consulta': datetime.now().isoformat()
            }

            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            page_source = self.driver.page_source

            # Buscar "Proveedor que atiende el numero"
            if "Proveedor que atiende el numero" in page_text or "Proveedor que atiende el número" in page_text:
                lineas = page_text.split('\n')
                for i, linea in enumerate(lineas):
                    if 'Proveedor que atiende' in linea or ('Proveedor' in linea and 'atiente' in linea):
                        if i + 1 < len(lineas):
                            proveedor = lineas[i + 1].strip()
                            if proveedor and proveedor not in ['Proveedor', 'Proveedores', 'que', 'atiente']:
                                resultados['proveedor_que_atiende'] = proveedor
                                resultados['companias'].append(proveedor)
                                logger.info(f"📌 Proveedor encontrado: {proveedor}")
                                break

            # Verificar si hay "No records found"
            if "No records found" in page_source and not resultados['proveedor_que_atiende']:
                logger.debug("ℹ️ No records found en página")
                return None

            # Si encontramos proveedor, actualizar estado
            if resultados['proveedor_que_atiende']:
                resultados['companias'] = '; '.join(resultados['companias'])
                return resultados

            return None

        except Exception as e:
            logger.error(f"❌ Error extrayendo resultados: {e}")
            return None

    def procesar_lote(self, numeros: List[str]) -> List[Dict]:
        """
        Procesa un lote de números

        Args:
            numeros: Lista de números a consultar

        Returns:
            Lista de resultados
        """
        resultados = []
        inicio_proceso = time.time()

        logger.info(f"🚀 Iniciando procesamiento de {len(numeros)} números")

        for idx, numero in enumerate(numeros, 1):
            logger.info(f"📊 [{idx}/{len(numeros)}] Procesando: {numero}")

            resultado = self.consultar_numero(numero)

            if resultado:
                resultados.append(resultado)
            else:
                # Esto no debería pasar, pero por seguridad
                resultados.append({
                    'numero_consultado': numero,
                    'companias': None,
                    'proveedor_que_atiende': None,
                    'estado': 'ERROR',
                    'duracion': 'N/A',
                    'mensaje': 'Error desconocido',
                    'fecha_consulta': datetime.now().isoformat()
                })

            # Progreso cada 10 números
            if idx % 10 == 0:
                tiempo_pasado = time.time() - inicio_proceso
                tasa = idx / tiempo_pasado
                logger.info(f"📈 Progreso: {idx}/{len(numeros)} ({idx/len(numeros)*100:.1f}%) - Velocidad: {tasa:.2f} nums/min")

        tiempo_total = time.time() - inicio_proceso
        logger.info(f"✅ Procesamiento completado: {len(numeros)} números en {tiempo_total:.1f}s ({len(numeros)/tiempo_total:.2f} nums/min)")

        return resultados

    def cerrar(self):
        """Cierra el driver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("✅ Driver cerrado correctamente")
            except:
                logger.warning("⚠ Error cerrando driver")
            finally:
                self.driver = None


def procesar_archivo_resultados(
    file_path: str,
    numeros: List[str],
    resultados: List[Dict]
) -> str:
    """
    Procesa resultados y genera archivo CSV

    Args:
        file_path: Ruta del archivo original
        numeros: Lista de números originales
        resultados: Lista de resultados

    Returns:
        Ruta del archivo CSV generado
    """
    import pandas as pd
    import os
    from app.config import get_settings

    settings = get_settings()

    # Crear DataFrame
    data = []
    for i, numero_original in enumerate(numeros):
        if i < len(resultados):
            resultado = resultados[i]
            data.append({
                'numero_original': numero_original,
                'numero_consultado': resultado.get('numero_consultado'),
                'estado': resultado.get('estado'),
                'duracion': resultado.get('duracion', 'N/A'),  # NUEVA COLUMNA
                'companias': resultado.get('companias'),
                'proveedor_que_atiende': resultado.get('proveedor_que_atiende'),
                'ciudad': resultado.get('ciudad'),
                'estado_geo': resultado.get('estado_geo'),
                'zona': resultado.get('zona'),
                'nir': resultado.get('nir'),
                'clave_inegi': resultado.get('clave_inegi'),
                'mensaje': resultado.get('mensaje'),
                'fecha_consulta': resultado.get('fecha_consulta')
            })
        else:
            # Si no hay resultado (error)
            data.append({
                'numero_original': numero_original,
                'numero_consultado': numero_original[-10:] if len(numero_original) >= 10 else numero_original,
                'estado': 'ERROR',
                'duracion': 'N/A',
                'companias': None,
                'proveedor_que_atiende': None,
                'mensaje': 'Error en procesamiento',
                'fecha_consulta': datetime.now().isoformat()
            })

    df = pd.DataFrame(data)

    # Reordenar columnas para duración después de estado
    cols = list(df.columns)
    if 'duracion' in cols:
        cols.remove('duracion')
        estado_idx = cols.index('estado')
        cols.insert(estado_idx + 1, 'duracion')
        df = df[cols]

    # Crear directorio de resultados
    os.makedirs(settings.RESULTS_DIR, exist_ok=True)

    # Generar nombre de archivo
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_filename = f"resultados_{timestamp}.csv"
    results_path = os.path.join(settings.RESULTS_DIR, results_filename)

    # Guardar CSV
    df.to_csv(results_path, index=False, encoding='utf-8')

    logger.info(f"💾 Resultados guardados en: {results_path}")

    return results_path
