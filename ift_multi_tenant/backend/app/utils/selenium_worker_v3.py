"""
Worker de Selenium ULTRA OPTIMIZADO para procesar números
Versión final con tiempos CONSISTENTES y optimizados
"""
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime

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


class SeleniumIFTWorker:
    """Worker de Selenium ULTRA OPTIMIZADO para consultar números IFT"""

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
        self.consultas_realizadas = 0
        self.max_consultas_por_sesion = 100  # Aumentado a 100

    def inicializar_driver(self) -> bool:
        """Inicializar Chrome Driver con configuración OPTIMIZADA"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless=new')

            # Optimizaciones ESSENCIALES para contenedores
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--disable-software-rasterizer')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-infobars')
            chrome_options.add_argument('--disable-notifications')
            chrome_options.add_argument('--disable-popup-blocking')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')

            # Memoria
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--shm-use-permanent-instance')
            chrome_options.add_argument('--memory-pressure-off')

            # Ventana
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--start-maximized')

            # User agent realista
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

            # Deshabilitar logging excesivo
            chrome_options.add_argument('--log-level=3')
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 60)  # Aumentado para cargar página

            # Page load timeout - aumentado a 90 segundos para página lenta del IFT
            self.driver.set_page_load_timeout(90)

            logger.info("✅ Driver inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"❌ Error inicializando driver: {e}")
            return False

    def health_check(self) -> bool:
        """Verifica si el driver responde"""
        try:
            if not self.driver:
                return False
            self.driver.current_url
            return True
        except:
            return False

    def cargar_pagina(self, max_retries=3) -> bool:
        """Cargar la página del IFT con reintentos automáticos"""
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    logger.warning(f"⚠ Reintentando cargar página (intento {attempt + 1}/{max_retries})...")
                    time.sleep(2)  # Esperar 2 segundos antes de reintentar

                logger.info(f"Cargando página: {self.URL}")
                self.driver.get(self.URL)

                self.wait.until(
                    EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
                )

                logger.info("✅ Página cargada")
                time.sleep(1)
                return True

            except Exception as e:
                logger.error(f"❌ Error cargando página (intento {attempt + 1}): {str(e)[:200]}")
                if attempt == max_retries - 1:
                    logger.error(f"❌ Falló después de {max_retries} intentos")
                    return False

        return False

    def limpiar_formulario_completo(self):
        """
        Limpia el formulario de forma COMPLETA
        Esta es la CLAVE para tiempos consistentes
        """
        try:
            # Limpiar campo de número
            campo_numero = self.driver.find_element(By.ID, "FORM_myform:TXT_NationalNumber")
            campo_numero.clear()
            campo_numero.send_keys("")  # Asegurar que esté vacío

            # Limpiar campo de zona si existe
            try:
                campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
                campo_zona.clear()
            except:
                pass  # No hay campo de zona

            # Ejecutar JavaScript para limpiar cualquier estado residual
            self.driver.execute_script("""
                // Limpiar campos
                document.getElementById('FORM_myform:TXT_NationalNumber').value = '';

                // Disparar eventos de limpieza
                var event = new Event('change', { bubbles: true });
                document.getElementById('FORM_myform:TXT_NationalNumber').dispatchEvent(event);

                // Resetear cualquier estado de AJAX
                if (typeof Prime !== 'undefined' && PrimeFaces) {
                    PrimeFaces.clearForm();
                }
            """)

            time.sleep(0.5)
            logger.debug("✅ Formulario limpiado completamente")

        except Exception as e:
            logger.warning(f"⚠ Error limpiando formulario: {e}")

    def consultar_numero(self, numero: str) -> Optional[Dict]:
        """
        Consultar un número con estrategia OPTIMIZADA

        CLAVE: Recarga página entre consultas para consistencia
        """
        inicio = time.time()

        try:
            logger.info(f"🔍 Consultando: {numero}")

            # RECARGAR PÁGINA ENTRE CONSULTAS (CLAVE para consistencia)
            # Esto asegura estado limpio y JavaScript reseteado
            self.driver.get(self.URL)
            time.sleep(2)  # Esperar que JavaScript cargue

            # Esperar a que el campo esté disponible
            campo_numero = self.wait.until(
                EC.element_to_be_clickable((By.ID, "FORM_myform:TXT_NationalNumber"))
            )

            # Limpiar y ingresar número
            campo_numero.clear()
            time.sleep(0.3)

            # Ingresar número
            campo_numero.send_keys(numero)
            time.sleep(0.5)

            # Hacer clic en buscar
            boton = self.driver.find_element(By.ID, "FORM_myform:BTN_publicSearch")
            self.driver.execute_script("arguments[0].click();", boton)

            # Esperar resultados con timeout OPTIMIZADO
            self.esperar_resultados_optimizado()

            # Extraer resultados
            resultado = self.extraer_resultados(numero)

            tiempo_total = time.time() - inicio

            if resultado:
                resultado['duracion'] = f"{tiempo_total:.1f}s"
                logger.info(f"✅ {numero} - {tiempo_total:.1f}s - {resultado.get('proveedor_que_atiende', 'N/A')}")
                self.consultas_realizadas += 1
            else:
                # NO_ENCONTRADO
                resultado = {
                    'numero_consultado': numero,
                    'companias': None,
                    'proveedor_que_atiende': None,
                    'estado': 'NO_ENCONTRADO',
                    'duracion': f"{tiempo_total:.1f}s",
                    'mensaje': 'No se encontraron resultados',
                    'fecha_consulta': datetime.now().isoformat()
                }
                logger.info(f"ℹ️ {numero} - {tiempo_total:.1f}s - NO ENCONTRADO")
                self.consultas_realizadas += 1

            # Delay entre consultas
            time.sleep(self.delay)

            return resultado

        except Exception as e:
            tiempo_total = time.time() - inicio
            logger.error(f"❌ Error con {numero}: {e} ({tiempo_total:.1f}s)")
            return {
                'numero_consultado': numero,
                'companias': None,
                'proveedor_que_atiende': None,
                'estado': 'ERROR',
                'duracion': f"{tiempo_total:.1f}s",
                'mensaje': str(e),
                'fecha_consulta': datetime.now().isoformat()
            }

    def esperar_resultados_optimizado(self):
        """
        Espera resultados con estrategia OPTIMIZADA

        Timeout reducido de 10s a 6s para mayor velocidad
        """
        max_wait = 6  # REDUCIDO de 10 a 6 segundos
        check_interval = 0.2
        waited = 0

        while waited < max_wait:
            try:
                page_text = self.driver.find_element(By.TAG_NAME, "body").text

                # Buscar indicadores específicos
                if "Proveedor que atiende" in page_text:
                    logger.debug(f"✅ Proveedor detectado en {waited:.1f}s")
                    break

                if "No records found" in page_text:
                    logger.debug(f"✅ No records found en {waited:.1f}s")
                    break

                time.sleep(check_interval)
                waited += check_interval

            except:
                time.sleep(check_interval)
                waited += check_interval

        if waited >= max_wait:
            logger.warning(f"⏱ Timeout esperando resultados ({max_wait}s)")

        time.sleep(0.5)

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

            # Buscar proveedor
            if "Proveedor que atiende" in page_text:
                lineas = page_text.split('\n')
                for i, linea in enumerate(lineas):
                    if 'Proveedor que atiende' in linea:
                        if i + 1 < len(lineas):
                            proveedor = lineas[i + 1].strip()
                            if proveedor and proveedor not in ['Proveedor', 'que']:
                                resultados['proveedor_que_atiende'] = proveedor
                                resultados['companias'].append(proveedor)
                                break

            # Verificar No records found
            if "No records found" in page_source and not resultados['proveedor_que_atiende']:
                return None

            if resultados['proveedor_que_atiende']:
                resultados['companias'] = '; '.join(resultados['companias'])
                return resultados

            return None

        except Exception as e:
            logger.error(f"❌ Error extrayendo: {e}")
            return None

    def procesar_lote(self, numeros: List[str]) -> List[Dict]:
        """Procesa un lote de números"""
        resultados = []
        inicio_proceso = time.time()

        logger.info(f"🚀 Procesando {len(numeros)} números")

        for idx, numero in enumerate(numeros, 1):
            logger.info(f"📊 [{idx}/{len(numeros)}] {numero}")

            resultado = self.consultar_numero(numero)
            if resultado:
                resultados.append(resultado)

            if idx % 5 == 0:
                tiempo = time.time() - inicio_proceso
                tasa = idx / tiempo if tiempo > 0 else 0
                logger.info(f"📈 Progreso: {idx}/{len(numeros)} - {tasa:.2f} nums/min")

        tiempo_total = time.time() - inicio_proceso
        logger.info(f"✅ Completado: {len(numeros)} números en {tiempo_total:.1f}s ({len(numeros)/tiempo_total:.2f} nums/min)")

        return resultados

    def cerrar(self):
        """Cierra el driver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("✅ Driver cerrado")
            except:
                pass
            self.driver = None


def procesar_archivo_resultados(
    file_path: str,
    numeros: List[str],
    resultados: List[Dict]
) -> str:
    """Procesa resultados y genera CSV"""
    import pandas as pd
    import os

    settings = get_settings()

    data = []
    for i, numero_original in enumerate(numeros):
        if i < len(resultados):
            resultado = resultados[i]
            data.append({
                'numero_original': numero_original,
                'numero_consultado': resultado.get('numero_consultado'),
                'estado': resultado.get('estado'),
                'duracion': resultado.get('duracion', 'N/A'),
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
            data.append({
                'numero_original': numero_original,
                'numero_consultado': numero_original[-10:] if len(numero_original) >= 10 else numero_original,
                'estado': 'ERROR',
                'duracion': 'N/A',
                'companias': None,
                'proveedor_que_atiende': None,
                'mensaje': 'Error',
                'fecha_consulta': datetime.now().isoformat()
            })

    df = pd.DataFrame(data)

    # Ordenar columnas (duracion después de estado)
    cols = list(df.columns)
    if 'duracion' in cols:
        cols.remove('duracion')
        estado_idx = cols.index('estado')
        cols.insert(estado_idx + 1, 'duracion')
        df = df[cols]

    os.makedirs(settings.RESULTS_DIR, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_filename = f"resultados_{timestamp}.csv"
    results_path = os.path.join(settings.RESULTS_DIR, results_filename)

    df.to_csv(results_path, index=False, encoding='utf-8')

    logger.info(f"💾 Guardado: {results_path}")

    return results_path
