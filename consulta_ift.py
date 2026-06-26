#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para automatizar consultas de numeración en el SNS del IFT
Uso legítimo para distribuidores validar líneas

NO existe API pública - Este script usa Selenium para simular navegador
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
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Configuración de logging - UTF-8 para archivo
file_handler = logging.FileHandler('ift_consultas.log', encoding='utf-8')
file_handler.setLevel(logging.INFO)

# Consola con ASCII seguro para Windows
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[file_handler, console_handler]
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
                                  IMPORTANTE: No reducir para no sobrecargar el servidor
        """
        self.delay_entre_consultas = delay_entre_consultas
        self.driver = None
        self.wait = None
        self.headless = headless
        self.consultas_realizadas = 0
        self.consultas_exitosas = 0
        self.consultas_fallidas = 0

    def inicializar_driver(self):
        """Configurar e iniciar el driver de Selenium"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless')

            # Opciones necesarias paraheadless mode
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 30)

            logger.info("[OK] Driver de Selenium inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"[ERROR] Error al inicializar el driver: {e}")
            logger.error("Asegúrate de tener ChromeDriver instalado")
            return False

    def cargar_pagina(self):
        """Cargar la página principal del SNS"""
        try:
            logger.info(f"Cargando página: {self.URL}")
            self.driver.get(self.URL)

            # Esperar a que el campo de número nacional esté presente y visible
            # Aumentamos el timeout para sitios lentos
            wait_carga = WebDriverWait(self.driver, 60)
            wait_carga.until(
                EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
            )

            logger.info("[OK] Página cargada correctamente")
            time.sleep(3)  # Esperar adicional para que cargue todo el JS
            return True

        except TimeoutException:
            logger.error("[ERROR] Timeout al cargar la página")
            logger.error("Verifica tu conexión a internet")
            return False
        except Exception as e:
            logger.error(f"[ERROR] Error al cargar la página: {e}")
            return False

    def limpiar_formulario(self):
        """Limpiar los campos del formulario"""
        try:
            # Limpiar campo de número nacional
            campo_numero = self.driver.find_element(By.ID, "FORM_myform:TXT_NationalNumber")
            campo_numero.clear()

            # Limpiar campo de zona
            campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
            campo_zona.clear()

            logger.debug("[OK] Formulario limpiado")
            return True

        except Exception as e:
            logger.error(f"[ERROR] Error al limpiar formulario: {e}")
            return False

    def consultar_numero(self, numero_nacional: str, zona: str = None, recargar: bool = True) -> Optional[Dict]:
        """
        Consultar un número DN específico

        Args:
            numero_nacional: Número de 10 dígitos (ej: 5512345678)
            zona: Opcional, dígito de zona (2-9)
            recargar: Si True, recarga la página antes de la consulta (para múltiples consultas)

        Returns:
            Diccionario con los resultados o None si falla
        """
        try:
            logger.info(f"Consultando número: {numero_nacional}")

            # Recargar la página para asegurar formulario limpio
            if recargar:
                self.driver.get(self.URL)
                time.sleep(5)  # Esperar a que cargue completamente

            # Crear un nuevo wait para esta consulta
            wait_consulta = WebDriverWait(self.driver, 20)

            # Ingresar el número nacional
            campo_numero = wait_consulta.until(
                EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
            )
            campo_numero.clear()
            campo_numero.send_keys(numero_nacional)

            # Si se proporciona zona, ingresarla
            if zona:
                campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
                campo_zona.clear()
                campo_zona.send_keys(zona)

            # Esperar a que el botón de búsqueda se habilite (JS lo habilita)
            time.sleep(1)

            # Hacer clic en el botón de búsqueda
            boton_buscar = wait_consulta.until(
                EC.element_to_be_clickable((By.ID, "FORM_myform:BTN_publicSearch"))
            )
            boton_buscar.click()

            # Esperar a que aparezcan los resultados (AJAX call)
            time.sleep(4)

            # Extraer los resultados
            resultados = self.extraer_resultados()

            self.consultas_realizadas += 1
            if resultados:
                self.consultas_exitosas += 1
                logger.info(f"[OK] Consulta exitosa para: {numero_nacional}")
            else:
                self.consultas_fallidas += 1
                logger.warning(f"[SIN RESULTADOS] No se encontraron resultados para: {numero_nacional}")

            # Delay entre consultas para no sobrecargar el servidor
            logger.debug(f"Esperando {self.delay_entre_consultas}s antes de la siguiente consulta...")
            time.sleep(self.delay_entre_consultas)

            return resultados

        except TimeoutException:
            logger.error(f"[ERROR] Timeout al consultar número: {numero_nacional}")
            self.consultas_fallidas += 1
            return None
        except Exception as e:
            logger.error(f"[ERROR] Error al consultar número {numero_nacional}: {e}")
            self.consultas_fallidas += 1
            return None

    def extraer_resultados(self) -> Optional[Dict]:
        """Extraer la información de los resultados de la consulta"""
        try:
            resultados = {
                'numero_nacional': None,
                'companias': [],
                'ciudad': None,
                'estado': None,
                'zona': None,
                'nir': None,
                'clave_inegi': None,
                'numeracion_asignada': None,
                'marcacion_nacional': None,
                'marcacion_internacional': None,
                'fecha_consulta': datetime.now().isoformat()
            }

            # Buscar información en el panel de poblaciones
            try:
                panel_poblaciones = self.driver.find_element(By.ID, "FORM_myform:P_containerpoblaciones")
                texto_poblaciones = panel_poblaciones.text

                # Extraer ciudad si está disponible
                if "CIUDAD" in texto_poblaciones.upper() or "POBLACIÓN" in texto_poblaciones.upper():
                    lineas = texto_poblaciones.split('\n')
                    for linea in lineas:
                        if linea.strip() and 'CIUDAD' not in linea and 'POBLACIÓN' not in linea:
                            resultados['ciudad'] = linea.strip()
                            break
            except NoSuchElementException:
                logger.debug("No se encontró panel de poblaciones")

            # Buscar información de numeración asignada
            try:
                panel_numeracion = self.driver.find_element(By.ID, "FORM_myform:P_containernumeracion")
                texto_numeracion = panel_numeracion.text

                # Buscar compañías en el texto
                lineas = texto_numeracion.split('\n')
                for linea in lineas:
                    linea = linea.strip()
                    # Palabras clave que indican compañías
                    if any(x in linea.upper() for x in ['TELEFÓNICA', 'MOVISTAR', 'TELCEL', 'AT&T', 'UNIFÓN', 'MAXCOM', 'TELMEX']):
                        if linea and linea not in resultados['companias']:
                            resultados['companias'].append(linea)

                if resultados['companias']:
                    resultados['numeracion_asignada'] = '; '.join(resultados['companias'])
            except NoSuchElementException:
                logger.debug("No se encontró panel de numeración")

            # Buscar en tablas de resultados (datatable)
            try:
                tablas = self.driver.find_elements(By.CLASS_NAME, "mycustomtable")
                for tabla in tablas:
                    texto_tabla = tabla.text.upper()

                    # Buscar tabla de compañías
                    if "EMPRESA" in texto_tabla or "CONCESIONARIO" in texto_tabla:
                        filas = tabla.find_elements(By.TAG_NAME, "tr")
                        for fila in filas[1:]:  # Skip header
                            try:
                                celdas = fila.find_elements(By.TAG_NAME, "td")
                                if celdas and len(celdas) > 0:
                                    compania = celdas[0].text.strip()
                                    if compania and "No records" not in compania:
                                        if compania not in resultados['companias']:
                                            resultados['companias'].append(compania)
                            except:
                                pass

                    # Buscar tabla de ciudades/poblaciones
                    if "NOMBRE" in texto_tabla and ("CIUDAD" in texto_tabla or "POBLACIÓN" in texto_tabla):
                        filas = tabla.find_elements(By.TAG_NAME, "tr")
                        for fila in filas[1:]:  # Skip header
                            try:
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
            except Exception as e:
                logger.debug(f"No se pudieron extraer datos de tablas: {e}")

            # Si no encontramos resultados, verificar si hay mensaje de "No records found"
            if not resultados['companias'] and not resultados['ciudad']:
                try:
                    # Buscar mensajes de error o sin resultados
                    page_source = self.driver.page_source
                    if "No records found" in page_source or "No se encontraron registros" in page_source:
                        logger.debug("No se encontraron registros para este número")
                        return None
                except:
                    pass

            # Retornar resultados solo si hay información útil
            if resultados['companias'] or resultados['ciudad']:
                return resultados
            else:
                return None

        except Exception as e:
            logger.error(f"Error al extraer resultados: {e}")
            return None

    def procesar_archivo(self, archivo_input: str, archivo_output: str,
                        columna_numero: str = 'numero'):
        """
        Procesar un archivo CSV con números DN

        Args:
            archivo_input: Ruta al archivo de entrada (CSV)
            archivo_output: Ruta al archivo de salida (CSV)
            columna_numero: Nombre de la columna con los números (default: 'numero')
        """
        try:
            logger.info(f"Procesando archivo: {archivo_input}")

            # Leer archivo de entrada
            numeros = self.leer_archivo(archivo_input, columna_numero)

            if not numeros:
                logger.error("No se encontraron números válidos en el archivo")
                return False

            logger.info(f"Se encontraron {len(numeros)} números para procesar")

            # Procesar cada número
            resultados_completos = []

            for idx, numero in enumerate(numeros, 1):
                logger.info(f"[{idx}/{len(numeros)}] Procesando: {numero}")

                # Limpiar y validar número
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

                # Realizar consulta (recargar página solo si no es la primera)
                recargar_pagina = (idx > 1)
                resultado = self.consultar_numero(numero_limpio, recargar=recargar_pagina)

                if resultado:
                    resultado['numero_original'] = numero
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

                # Mostrar progreso cada 10 consultas
                if idx % 10 == 0:
                    logger.info(f"Progreso: {idx}/{len(numeros)} consultas realizadas")

            # Guardar resultados
            self.guardar_resultados(resultados_completos, archivo_output)

            # Imprimir resumen final
            self.imprimir_resumen(len(numeros), archivo_output)

            return True

        except Exception as e:
            logger.error(f"Error al procesar archivo: {e}")
            return False

    def limpiar_numero(self, numero: str) -> Optional[str]:
        """
        Limpiar y validar número telefónico

        Args:
            numero: Número que puede contener espacios, guiones, paréntesis

        Returns:
            Número limpio de 10 dígitos o None si es inválido
        """
        # Eliminar caracteres no numéricos
        numero_limpio = ''.join(c for c in numero if c.isdigit())

        # Validar longitud
        if len(numero_limpio) == 10:
            return numero_limpio
        elif len(numero_limpio) > 10:
            # Si tiene más de 10, tomar los últimos 10
            return numero_limpio[-10:]
        else:
            return None

    def leer_archivo(self, archivo: str, columna: str) -> List[str]:
        """Leer números de un archivo CSV"""
        try:
            numeros = []

            with open(archivo, 'r', encoding='utf-8-sig') as f:  # utf-8-sig para BOM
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

            # Obtener todos los campos únicos manteniendo orden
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
                'marcacion_nacional',
                'marcacion_internacional',
                'mensaje',
                'fecha_consulta'
            ]

            # Obtener campos adicionales no en la lista base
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
                    # Crear copia para no modificar original
                    resultado_flat = resultado.copy()
                    writer.writerow(resultado_flat)

            logger.info(f"[OK] Resultados guardados en: {archivo_output}")

        except Exception as e:
            logger.error(f"Error al guardar resultados: {e}")

    def imprimir_resumen(self, total_numeros: int, archivo_output: str):
        """Imprimir resumen de consultas"""
        print("\n" + "=" * 70)
        print(" " * 15 + "RESUMEN DE CONSULTAS IFT")
        print("=" * 70)
        print(f"  Total de números a procesar:    {total_numeros}")
        print(f"  Consultas realizadas:           {self.consultas_realizadas}")
        print(f"  [OK] Consultas exitosas:           {self.consultas_exitosas}")
        print(f"  [X] Consultas fallidas/no enc:    {self.consultas_fallidas}")
        print(f"  Tasa de éxito:                  {(self.consultas_exitosas/max(self.consultas_realizadas,1)*100):.1f}%")
        print(f"\n  Archivo de resultados:           {archivo_output}")
        print(f"  Log de errores:                 ift_consultas.log")
        print("=" * 70 + "\n")

    def cerrar(self):
        """Cerrar el driver de Selenium"""
        if self.driver:
            self.driver.quit()
            logger.info("[OK] Driver cerrado correctamente")


def main():
    """Función principal"""
    print("\n" + "=" * 70)
    print(" " * 10 + "CONSULTADOR AUTOMÁTICO DE NUMERACIÓN IFT - SNS")
    print("=" * 70)
    print("\n  Script para validar líneas telefónicas (uso legítimo distribuidores)")
    print("  NOTA: Este sistema usa Selenium (NO existe API pública)\n")

    # Configuración
    HEADLESS = False  # Cambiar a False para ver el navegador trabajar
    DELAY = 3.0      # Segundos entre consultas (NO reducir - respeto al servidor)

    # Archivos
    archivo_input = "numeros_a_consultar.csv"
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archivo_output = f"resultados_{timestamp}.csv"

    # Verificar que existe el archivo de entrada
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

    # Crear instancia del consultor
    consultor = IFTConsultaNumeracion(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        # Inicializar driver
        if not consultor.inicializar_driver():
            print("\n[ERROR] Error al inicializar Chrome. Asegúrate de tener:")
            print("  1. Chrome instalado")
            print("  2. ChromeDriver instalado y en PATH")
            print("     Descargar: https://chromedriver.chromium.org/")
            return

        # Cargar página
        if not consultor.cargar_pagina():
            print("\n[ERROR] Error al cargar la página del IFT")
            print("  Verifica tu conexión a internet")
            return

        # Procesar archivo
        print("\n" + "-" * 70)
        print("  Iniciando procesamiento de números...")
        print("-" * 70 + "\n")

        consultor.procesar_archivo(archivo_input, archivo_output)

    except KeyboardInterrupt:
        print("\n\n⚠ Proceso interrumpido por el usuario (Ctrl+C)")
        print("  Los resultados parciales se han guardado")
    except Exception as e:
        print(f"\n[ERROR] Error inesperado: {e}")
        logger.exception("Error inesperado en main()")
    finally:
        consultor.cerrar()


if __name__ == "__main__":
    main()
