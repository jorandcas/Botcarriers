#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para automatizar consultas de numeración en el SNS del IFT
VERSIÓN CON AUTOMATIC CHROMEDRIVER DOWNLOAD

Uso legítimo para distribuidores validar líneas
"""

import time
import csv
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import sys

# Selenium imports
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# WebDriver Manager para descarga automática
from webdriver_manager.chrome import ChromeDriverManager

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ift_consultas.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class IFTConsultaNumeracion:
    """Clase principal para consultar numeración en el SNS del IFT"""

    URL = "https://sns.ift.org.mx:8081/sns-frontend/consulta-numeracion/numeracion-geografica.xhtml"

    def __init__(self, headless: bool = True, delay_entre_consultas: float = 3.0):
        """
        Inicializar el consultor

        Args:
            headless: Si True, ejecuta el navegador en modo headless (sin ventana)
            delay_entre_consultas: Segundos a esperar entre consultas (default: 3)
        """
        self.delay_entre_consultas = delay_entre_consultas
        self.driver = None
        self.wait = None
        self.headless = headless
        self.consultas_realizadas = 0
        self.consultas_exitosas = 0
        self.consultas_fallidas = 0

    def inicializar_driver(self):
        """Configurar e iniciar el driver de Selenium con descarga automática de ChromeDriver"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless')

            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

            # Usar webdriver-manager para descargar automáticamente ChromeDriver
            logger.info("Descargando/inicializando ChromeDriver automáticamente...")
            service = Service(ChromeDriverManager().install())

            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 15)

            logger.info("✓ Driver de Selenium inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"✗ Error al inicializar el driver: {e}")
            logger.error("Asegúrate de tener Chrome instalado")
            return False

    def cargar_pagina(self):
        """Cargar la página principal del SNS"""
        try:
            logger.info(f"Cargando página: {self.URL}")
            self.driver.get(self.URL)

            # Esperar a que el campo de número nacional esté presente
            self.wait.until(
                EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
            )

            logger.info("✓ Página cargada correctamente")
            time.sleep(2)
            return True

        except TimeoutException:
            logger.error("✗ Timeout al cargar la página")
            logger.error("Verifica tu conexión a internet")
            return False
        except Exception as e:
            logger.error(f"✗ Error al cargar la página: {e}")
            return False

    def limpiar_formulario(self):
        """Limpiar los campos del formulario"""
        try:
            campo_numero = self.driver.find_element(By.ID, "FORM_myform:TXT_NationalNumber")
            campo_numero.clear()

            campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
            campo_zona.clear()

            logger.debug("✓ Formulario limpiado")
            return True

        except Exception as e:
            logger.error(f"✗ Error al limpiar formulario: {e}")
            return False

    def consultar_numero(self, numero_nacional: str, zona: str = None) -> Optional[Dict]:
        """Consultar un número DN específico"""
        try:
            logger.info(f"Consultando número: {numero_nacional}")

            self.limpiar_formulario()

            campo_numero = self.driver.find_element(By.ID, "FORM_myform:TXT_NationalNumber")
            campo_numero.send_keys(numero_nacional)

            if zona:
                campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
                campo_zona.send_keys(zona)

            time.sleep(1)

            boton_buscar = self.wait.until(
                EC.element_to_be_clickable((By.ID, "FORM_myform:BTN_publicSearch"))
            )
            boton_buscar.click()

            time.sleep(4)

            resultados = self.extraer_resultados()

            self.consultas_realizadas += 1
            if resultados:
                self.consultas_exitosas += 1
                logger.info(f"✓ Consulta exitosa para: {numero_nacional}")
            else:
                self.consultas_fallidas += 1
                logger.warning(f"✗ No se encontraron resultados para: {numero_nacional}")

            time.sleep(self.delay_entre_consultas)

            return resultados

        except TimeoutException:
            logger.error(f"✗ Timeout al consultar número: {numero_nacional}")
            self.consultas_fallidas += 1
            return None
        except Exception as e:
            logger.error(f"✗ Error al consultar número {numero_nacional}: {e}")
            self.consultas_fallidas += 1
            return None

    def extraer_resultados(self) -> Optional[Dict]:
        """Extraer la información de los resultados de la consulta"""
        try:
            resultados = {
                'companias': [],
                'ciudad': None,
                'estado_geo': None,
                'zona': None,
                'nir': None,
                'clave_inegi': None,
                'numeracion_asignada': None,
                'fecha_consulta': datetime.now().isoformat()
            }

            page_text = self.driver.page_source

            # Extraer información de las secciones
            try:
                panel_poblaciones = self.driver.find_element(By.ID, "FORM_myform:P_containerpoblaciones")
                texto = panel_poblaciones.text
                if texto and "No records found" not in texto:
                    resultados['ciudad'] = texto.split('\n')[0] if texto else None
            except:
                pass

            try:
                panel_numeracion = self.driver.find_element(By.ID, "FORM_myform:P_containernumeracion")
                texto = panel_numeracion.text

                # Buscar nombres de compañías
                companias_keywords = ['MOVISTAR', 'TELEFÓNICA', 'TELCEL', 'AT&T', 'AT&T', 'UNIFÓN', 'MAXCOM', 'TELMEX', 'TOTALPLAY']
                for keyword in companias_keywords:
                    if keyword in texto.upper():
                        # Extraer línea completa con la compañía
                        for linea in texto.split('\n'):
                            if keyword in linea.upper() and linea.strip():
                                compania = linea.strip()
                                if compania not in resultados['companias']:
                                    resultados['companias'].append(compania)
            except:
                pass

            # Buscar en tablas
            try:
                tablas = self.driver.find_elements(By.CLASS_NAME, "mycustomtable")
                for tabla in tablas:
                    texto = tabla.text

                    if "EMPRESA" in texto or "CONCESIONARIO" in texto:
                        filas = tabla.find_elements(By.TAG_NAME, "tr")
                        for fila in filas[1:]:
                            celdas = fila.find_elements(By.TAG_NAME, "td")
                            if celdas:
                                compania = celdas[0].text.strip()
                                if compania and "No records" not in compania and compania not in resultados['companias']:
                                    resultados['companias'].append(compania)

                    if "NOMBRE" in texto and ("CIUDAD" in texto or "POBLACIÓN" in texto):
                        filas = tabla.find_elements(By.TAG_NAME, "tr")
                        for fila in filas[1:]:
                            celdas = fila.find_elements(By.TAG_NAME, "td")
                            if celdas and len(celdas) > 0:
                                ciudad = celdas[0].text.strip()
                                if ciudad and "No records" not in ciudad and ciudad != 'NOMBRE':
                                    resultados['ciudad'] = ciudad
                                    if len(celdas) > 1:
                                        resultados['clave_inegi'] = celdas[1].text.strip()
                                    break
            except:
                pass

            if "No records found" in page_text:
                logger.debug("No se encontraron registros para este número")
                return None

            if resultados['companias'] or resultados['ciudad']:
                return resultados
            else:
                return None

        except Exception as e:
            logger.error(f"Error al extraer resultados: {e}")
            return None

    def procesar_archivo(self, archivo_input: str, archivo_output: str, columna_numero: str = 'numero'):
        """Procesar un archivo CSV con números DN"""
        try:
            logger.info(f"Procesando archivo: {archivo_input}")
            numeros = self.leer_archivo(archivo_input, columna_numero)

            if not numeros:
                logger.error("No se encontraron números válidos en el archivo")
                return False

            logger.info(f"Se encontraron {len(numeros)} números para procesar")
            resultados_completos = []

            for idx, numero in enumerate(numeros, 1):
                logger.info(f"[{idx}/{len(numeros)}] Procesando: {numero}")
                numero_limpio = self.limpiar_numero(numero)

                if not numero_limpio:
                    logger.warning(f"Número inválido: {numero}")
                    resultados_completos.append({
                        'numero_original': numero,
                        'numero_consultado': numero,
                        'estado': 'ERROR',
                        'companias': 'N/A',
                        'mensaje': 'Número inválido (debe tener 10 dígitos)',
                        'fecha_consulta': datetime.now().isoformat()
                    })
                    continue

                resultado = self.consultar_numero(numero_limpio)

                if resultado:
                    resultado['numero_original'] = numero
                    resultado['numero_consultado'] = numero_limpio
                    resultado['estado'] = 'EXITOSO'
                    resultado['companias'] = '; '.join(resultado['companias']) if resultado['companias'] else 'No disponible'
                    resultados_completos.append(resultado)
                else:
                    resultados_completos.append({
                        'numero_original': numero,
                        'numero_consultado': numero_limpio,
                        'estado': 'NO_ENCONTRADO',
                        'companias': 'No encontrado',
                        'ciudad': 'N/A',
                        'mensaje': 'No se encontraron resultados en el sistema IFT',
                        'fecha_consulta': datetime.now().isoformat()
                    })

                if idx % 10 == 0:
                    logger.info(f"Progreso: {idx}/{len(numeros)} consultas realizadas")

            self.guardar_resultados(resultados_completos, archivo_output)
            self.imprimir_resumen(len(numeros), archivo_output)
            return True

        except Exception as e:
            logger.error(f"Error al procesar archivo: {e}")
            return False

    def limpiar_numero(self, numero: str) -> Optional[str]:
        """Limpiar y validar número telefónico"""
        numero_limpio = ''.join(c for c in numero if c.isdigit())

        if len(numero_limpio) == 10:
            return numero_limpio
        elif len(numero_limpio) > 10:
            return numero_limpio[-10:]
        else:
            return None

    def leer_archivo(self, archivo: str, columna: str) -> List[str]:
        """Leer números de un archivo CSV"""
        try:
            numeros = []

            with open(archivo, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if columna in row and row[columna]:
                        numero = row[columna].strip()
                        if numero:
                            numeros.append(numero)

            return numeros

        except Exception as e:
            logger.error(f"Error al leer archivo: {e}")
            return []

    def guardar_resultados(self, resultados: List[Dict], archivo_output: str):
        """Guardar los resultados en un archivo CSV"""
        try:
            if not resultados:
                logger.warning("No hay resultados para guardar")
                return

            campo_order = [
                'numero_original',
                'numero_consultado',
                'estado',
                'companias',
                'ciudad',
                'estado_geo',
                'zona',
                'nir',
                'clave_inegi',
                'numeracion_asignada',
                'mensaje',
                'fecha_consulta'
            ]

            campos_extra = set()
            for r in resultados:
                for key in r.keys():
                    if key not in campo_order:
                        campos_extra.add(key)

            campos = campo_order + list(campos_extra)

            with open(archivo_output, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=campos, extrasaction='ignore')
                writer.writeheader()
                for resultado in resultados:
                    resultado_flat = resultado.copy()
                    writer.writerow(resultado_flat)

            logger.info(f"✓ Resultados guardados en: {archivo_output}")

        except Exception as e:
            logger.error(f"Error al guardar resultados: {e}")

    def imprimir_resumen(self, total_numeros: int, archivo_output: str):
        """Imprimir resumen de consultas"""
        print("\n" + "=" * 70)
        print(" " * 15 + "RESUMEN DE CONSULTAS IFT")
        print("=" * 70)
        print(f"  Total de números a procesar:    {total_numeros}")
        print(f"  Consultas realizadas:           {self.consultas_realizadas}")
        print(f"  ✓ Consultas exitosas:           {self.consultas_exitosas}")
        print(f"  ✗ Consultas fallidas/no enc:    {self.consultas_fallidas}")
        if self.consultas_realizadas > 0:
            print(f"  Tasa de éxito:                  {(self.consultas_exitosas/self.consultas_realizadas*100):.1f}%")
        print(f"\n  Archivo de resultados:           {archivo_output}")
        print(f"  Log de errores:                 ift_consultas.log")
        print("=" * 70 + "\n")

    def cerrar(self):
        """Cerrar el driver de Selenium"""
        if self.driver:
            self.driver.quit()
            logger.info("✓ Driver cerrado correctamente")


def main():
    """Función principal"""
    print("\n" + "=" * 70)
    print(" " * 10 + "CONSULTADOR AUTOMÁTICO DE NUMERACIÓN IFT - SNS")
    print("=" * 70)
    print("\n  Script para validar líneas telefónicas (uso legítimo distribuidores)")
    print("  NOTA: Este sistema usa Selenium (NO existe API pública)\n")

    # Configuración
    HEADLESS = True
    DELAY = 3.0

    # Archivos
    archivo_input = "numeros_a_consultar.csv"
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archivo_output = f"resultados_{timestamp}.csv"

    # Verificar archivo de entrada
    if not Path(archivo_input).exists():
        print(f"  ⚠ ERROR: No se encuentra el archivo '{archivo_input}'")
        print(f"\n  Pasos a seguir:")
        print(f"  1. Crea un archivo CSV llamado '{archivo_input}'")
        print(f"  2. Debe tener una columna llamada 'numero'")
        print(f"  3. Ejemplo de contenido:")
        print(f"     numero")
        print(f"     5512345678")
        print(f"     5598765432")
        print(f"     8112345678")
        print()
        return

    # Mostrar configuración
    print(f"  Configuración:")
    print(f"  - Modo headless:                {HEADLESS}")
    print(f"  - Delay entre consultas:        {DELAY}s")
    print(f"  - Archivo entrada:              {archivo_input}")
    print(f"  - Archivo salida:               {archivo_output}")
    print()

    # Crear instancia
    consultor = IFTConsultaNumeracion(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        if not consultor.inicializar_driver():
            print("\n✗ Error al inicializar Chrome. Asegúrate de tener Chrome instalado")
            return

        if not consultor.cargar_pagina():
            print("\n✗ Error al cargar la página del IFT")
            return

        print("\n" + "-" * 70)
        print("  Iniciando procesamiento de números...")
        print("-" * 70 + "\n")

        consultor.procesar_archivo(archivo_input, archivo_output)

    except KeyboardInterrupt:
        print("\n\n⚠ Proceso interrumpido por el usuario (Ctrl+C)")
    except Exception as e:
        print(f"\n✗ Error inesperado: {e}")
        logger.exception("Error en main()")
    finally:
        consultor.cerrar()


if __name__ == "__main__":
    main()
