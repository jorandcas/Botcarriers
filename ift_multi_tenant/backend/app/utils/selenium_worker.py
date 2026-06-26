"""
Worker de Selenium optimizado para procesar números
Adaptado del script original para funcionar en el entorno multi-tenant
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
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class SeleniumIFTWorker:
    """Worker de Selenium para consultar números IFT"""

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

    def inicializar_driver(self) -> bool:
        """Inicializar Chrome Driver"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless')

            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

            # Usar Selenium Manager (incluido en Selenium 4) - NO requiere webdriver-manager externo
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 60)  # Aumentado a 60 segundos para página IFT

            logger.info("Driver de Selenium inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"Error al inicializar el driver: {e}")
            return False

    def cargar_pagina(self) -> bool:
        """Cargar la página del IFT"""
        try:
            logger.info(f"Cargando página: {self.URL}")
            self.driver.get(self.URL)

            self.wait.until(
                EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
            )

            logger.info("Página cargada correctamente")
            time.sleep(1)
            return True

        except TimeoutException:
            logger.error("Timeout al cargar la página")
            return False
        except Exception as e:
            logger.error(f"Error al cargar la página: {e}")
            return False

    def consultar_numero(self, numero: str) -> Optional[Dict]:
        """
        Consultar un número específico

        Args:
            numero: Número de 10 dígitos

        Returns:
            Diccionario con resultados o None
        """
        max_retries = 3
        for retry in range(max_retries):
            try:
                logger.info(f"Consultando número: {numero} (intento {retry + 1}/{max_retries})")

                # Recargar la página para asegurar estado limpio
                if retry > 0:
                    self.driver.refresh()
                    time.sleep(2)
                    self.wait.until(
                        EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
                    )

                # Esperar a que el campo esté disponible e interactuable con timeout más corto
                from selenium.webdriver.support.ui import WebDriverWait as Wait2
                short_wait = Wait2(self.driver, 10)  # 10 segundos timeout

                campo_numero = short_wait.until(
                    EC.element_to_be_clickable((By.ID, "FORM_myform:TXT_NationalNumber"))
                )

                # Limpiar campo antes de ingresar nuevo número
                campo_numero.clear()
                time.sleep(0.3)  # Pausa después de limpiar

                # Ingresar número
                campo_numero.send_keys(numero)
                time.sleep(0.5)  # Esperar a que se ingrese el texto

                # Hacer clic en el botón de búsqueda
                boton_buscar = self.driver.find_element(By.ID, "FORM_myform:BTN_publicSearch")
                boton_buscar.click()

                # Esperar resultados
                self.esperar_resultados()

                # Extraer resultados
                resultado = self.extraer_resultados(numero)

                # Si llegamos aquí, tuvimos éxito
                if retry > 0:
                    logger.info(f"Número {numero} consultado exitosamente después de {retry} reintentos")

                # Delay entre consultas
                time.sleep(self.delay)

                return resultado

            except Exception as e:
                logger.warning(f"Intento {retry + 1} fallido para número {numero}: {str(e)}")
                if retry == max_retries - 1:
                    logger.error(f"Error consultando número {numero} después de {max_retries} intentos: {e}")
                    return None
                time.sleep(2)  # Esperar antes de reintentar
                continue

        return None

    def esperar_resultados(self):
        """Espera a que los resultados aparezcan (optimizado)"""
        max_wait = 4
        check_interval = 0.2
        waited = 0

        while waited < max_wait:
            try:
                page_text = self.driver.find_element(By.TAG_NAME, "body").text

                if "Proveedor que atiende" in page_text or "No records found" in page_text:
                    break

                time.sleep(check_interval)
                waited += check_interval
            except:
                time.sleep(check_interval)
                waited += check_interval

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
                'estado': 'NO_ENCONTRADO',
                'mensaje': 'No se encontraron resultados',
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
                            if proveedor and proveedor not in ['Proveedor', 'Proveedores', 'que']:
                                resultados['proveedor_que_atiende'] = proveedor
                                resultados['companias'].append(proveedor)
                                logger.info(f"Proveedor encontrado: {proveedor}")
                                break

            # Verificar si hay "No records found"
            if "No records found" in page_source and not resultados['proveedor_que_atiende']:
                return None

            # Si encontramos proveedor, actualizar estado
            if resultados['proveedor_que_atiende']:
                resultados['estado'] = 'EXITOSO'
                resultados['companias'] = '; '.join(resultados['companias'])
                return resultados

            return None

        except Exception as e:
            logger.error(f"Error extrayendo resultados: {e}")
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

        for idx, numero in enumerate(numeros, 1):
            logger.info(f"[{idx}/{len(numeros)}] Procesando: {numero}")

            resultado = self.consultar_numero(numero)

            if resultado:
                resultados.append(resultado)
            else:
                # Resultado para no encontrado
                resultados.append({
                    'numero_consultado': numero,
                    'companias': None,
                    'proveedor_que_atiende': None,
                    'estado': 'NO_ENCONTRADO',
                    'mensaje': 'No se encontraron resultados',
                    'fecha_consulta': datetime.now().isoformat()
                })

        return resultados

    def cerrar(self):
        """Cierra el driver"""
        if self.driver:
            self.driver.quit()
            logger.info("Driver cerrado correctamente")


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
                'companias': None,
                'proveedor_que_atiende': None,
                'mensaje': 'Error en procesamiento',
                'fecha_consulta': datetime.now().isoformat()
            })

    df = pd.DataFrame(data)

    # Crear directorio de resultados
    os.makedirs(settings.RESULTS_DIR, exist_ok=True)

    # Generar nombre de archivo
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_filename = f"resultados_{timestamp}.csv"
    results_path = os.path.join(settings.RESULTS_DIR, results_filename)

    # Guardar CSV
    df.to_csv(results_path, index=False, encoding='utf-8')

    logger.info(f"Resultados guardados en: {results_path}")

    return results_path
