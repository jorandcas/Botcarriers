#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para automatizar consultas de numeracion en el SNS del IFT
VERSION OPTIMIZADA - Tiempos reducidos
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

# WebDriver Manager para descarga automatica
from webdriver_manager.chrome import ChromeDriverManager

# Configuracion de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ift_consultas.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class IFTConsultaNumeracionOptimizado:
    """Clase principal para consultar numeracion en el SNS del IFT - VERSION OPTIMIZADA"""

    URL = "https://sns.ift.org.mx:8081/sns-frontend/consulta-numeracion/numeracion-geografica.xhtml"

    def __init__(self, headless: bool = True, delay_entre_consultas: float = 1.5):
        """
        Inicializar el consultor

        Args:
            headless: Si True, ejecuta el navegador en modo headless (sin ventana)
            delay_entre_consultas: Segundos a esperar entre consultas (default: 1.5 - optimizado)
        """
        self.delay_entre_consultas = delay_entre_consultas
        self.driver = None
        self.wait = None
        self.headless = headless
        self.consultas_realizadas = 0
        self.consultas_exitosas = 0
        self.consultas_fallidas = 0
        self.pagina_cargada = False  # Bandera para evitar recargas innecesarias

    def inicializar_driver(self):
        """Configurar e iniciar el driver de Selenium"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument('--headless')

            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

            logger.info("Inicializando ChromeDriver...")
            service = Service(ChromeDriverManager().install())

            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 15)  # Reducido de 30 a 15

            logger.info("Driver inicializado correctamente")
            return True

        except Exception as e:
            logger.error(f"Error al inicializar el driver: {e}")
            return False

    def cargar_pagina(self):
        """Cargar la pagina principal del SNS"""
        try:
            logger.info(f"Cargando pagina: {self.URL}")
            self.driver.get(self.URL)

            # Esperar a que el campo de numero nacional este presente
            self.wait.until(
                EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
            )

            logger.info("Pagina cargada correctamente")
            self.pagina_cargada = True
            time.sleep(1)  # Reducido de 2 a 1
            return True

        except TimeoutException:
            logger.error("Timeout al cargar la pagina")
            return False
        except Exception as e:
            logger.error(f"Error al cargar la pagina: {e}")
            return False

    def limpiar_formulario_rapido(self):
        """Limpiar los campos del formulario SIN recargar pagina"""
        try:
            # Limpiar usando JavaScript (mas rapido)
            self.driver.execute_script("""
                document.getElementById('FORM_myform:TXT_NationalNumber').value = '';
                document.getElementById('FORM_myform:TXT_Zona').value = '';
            """)
            return True
        except Exception as e:
            logger.debug(f"Error al limpiar formulario: {e}")
            return False

    def consultar_numero(self, numero_nacional: str, zona: str = None, recargar: bool = False) -> Optional[Dict]:
        """Consultar un numero DN especifico - VERSION OPTIMIZADA"""
        inicio = time.time()
        try:
            logger.info(f"Consultando numero: {numero_nacional}")

            # Recargar la pagina SOLO si se solicita explicitamente
            if recargar:
                self.driver.get(self.URL)
                time.sleep(2)  # Reducido de 5 a 2
                self.wait.until(
                    EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
                )

            # Limpiar formulario rapido (sin recargar)
            if not recargar:
                self.limpiar_formulario_rapido()

            # Ingresar el numero nacional
            campo_numero = self.driver.find_element(By.ID, "FORM_myform:TXT_NationalNumber")
            campo_numero.clear()
            campo_numero.send_keys(numero_nacional)

            # Si se proporciona zona, ingresarla
            if zona:
                campo_zona = self.driver.find_element(By.ID, "FORM_myform:TXT_Zona")
                campo_zona.clear()
                campo_zona.send_keys(zona)

            # Pequena pausa para que JavaScript procese
            time.sleep(0.5)  # Reducido de 1 a 0.5

            # Hacer clic en el boton de busqueda usando JavaScript
            self.driver.execute_script("document.getElementById('FORM_myform:BTN_publicSearch').click();")

            # Esperar resultados - OPTIMIZADO: buscar indicadores de carga
            self.esperar_resultados()

            # Extraer los resultados
            resultados = self.extraer_resultados()

            tiempo_total = time.time() - inicio

            self.consultas_realizadas += 1
            if resultados:
                self.consultas_exitosas += 1
                logger.info(f"Consulta exitosa para: {numero_nacional} - Tiempo: {tiempo_total:.1f}s")
            else:
                self.consultas_fallidas += 1
                logger.warning(f"No se encontraron resultados para: {numero_nacional} - Tiempo: {tiempo_total:.1f}s")

            # Delay optimizado entre consultas
            time.sleep(self.delay_entre_consultas)

            # Agregar duracion a los resultados
            if resultados:
                resultados['duracion'] = f"{tiempo_total:.1f}s"

            return resultados

        except Exception as e:
            tiempo_total = time.time() - inicio
            logger.error(f"Error al consultar numero {numero_nacional}: {e} - Tiempo: {tiempo_total:.1f}s")
            self.consultas_fallidas += 1
            return None

    def esperar_resultados(self):
        """Esperar a que los resultados aparezcan - OPTIMIZADO"""
        # Esperar a que aparezca algun indicador de resultados
        max_wait = 4  # Maximo 4 segundos (reducido de 6)
        check_interval = 0.2
        waited = 0

        while waited < max_wait:
            try:
                # Buscar cualquier indicador de que termino la carga
                page_text = self.driver.find_element(By.TAG_NAME, "body").text

                # Si encontramos texto de proveedor o "No records", terminamos
                if "Proveedor que atiende" in page_text or "No records found" in page_text:
                    break

                time.sleep(check_interval)
                waited += check_interval
            except:
                time.sleep(check_interval)
                waited += check_interval

        # Espera adicional minima para asegurar que todo cargo
        time.sleep(0.5)

    def extraer_resultados(self) -> Optional[Dict]:
        """Extraer la informacion de los resultados de la consulta"""
        try:
            resultados = {
                'companias': [],
                'ciudad': None,
                'estado_geo': None,
                'zona': None,
                'nir': None,
                'clave_inegi': None,
                'numeracion_asignada': None,
                'proveedor_que_atiende': None,
                'fecha_consulta': datetime.now().isoformat()
            }

            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            page_source = self.driver.page_source

            # Buscar "Proveedor que atiende el numero"
            try:
                if "Proveedor que atiende el numero" in page_text or "Proveedor que atiende el número" in page_text:
                    lineas = page_text.split('\n')
                    for i, linea in enumerate(lineas):
                        if 'Proveedor que atiende' in linea or ('Proveedor' in linea and 'atiente' in linea):
                            if i + 1 < len(lineas):
                                proveedor = lineas[i + 1].strip()
                                if proveedor and proveedor not in ['Proveedor', 'Proveedores', 'que']:
                                    resultados['proveedor_que_atiende'] = proveedor
                                    resultados['companias'].append(proveedor)
                                    logger.info(f"Proveedor: {proveedor}")
                                    break
            except:
                pass

            # Extraer informacion adicional (opcional, rapido)
            try:
                if not resultados['ciudad']:
                    panel_poblaciones = self.driver.find_element(By.ID, "FORM_myform:P_containerpoblaciones")
                    texto = panel_poblaciones.text
                    if texto and "No records found" not in texto and len(texto) < 100:
                        resultados['ciudad'] = texto.split('\n')[0] if texto else None
            except:
                pass

            # Retornar si tenemos algo
            if resultados['companias'] or resultados['ciudad'] or resultados['proveedor_que_atiende']:
                return resultados
            else:
                # Verificar si es "No records found"
                if "No records found" not in page_source:
                    logger.warning("No se encontro 'Proveedor que atiende' ni 'No records found'")
                return None

        except Exception as e:
            logger.error(f"Error al extraer resultados: {e}")
            return None

    def procesar_archivo(self, archivo_input: str, archivo_output: str, columna_numero: str = 'numero'):
        """Procesar un archivo CSV con numeros DN"""
        try:
            logger.info(f"Procesando archivo: {archivo_input}")
            numeros = self.leer_archivo(archivo_input, columna_numero)

            if not numeros:
                logger.error("No se encontraron numeros validos en el archivo")
                return False

            logger.info(f"Se encontraron {len(numeros)} numeros para procesar")
            logger.info(f"Tiempo estimado: ~{len(numeros) * 3:.0f} segundos ({len(numeros) * 3 / 60:.1f} minutos)")
            resultados_completos = []

            for idx, numero in enumerate(numeros, 1):
                logger.info(f"[{idx}/{len(numeros)}] Procesando: {numero}")
                numero_limpio = self.limpiar_numero(numero)

                if not numero_limpio:
                    logger.warning(f"Numero invalido: {numero}")
                    resultados_completos.append({
                        'numero_original': numero,
                        'numero_consultado': numero,
                        'estado': 'ERROR',
                        'duracion': 'N/A',
                        'companias': 'N/A',
                        'mensaje': 'Numero invalido (debe tener 10 digitos)',
                        'fecha_consulta': datetime.now().isoformat()
                    })
                    continue

                # Recargar pagina solo para el primer numero
                recargar_pagina = (idx == 1)
                resultado = self.consultar_numero(numero_limpio, recargar=recargar_pagina)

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
                        'duracion': 'N/A',
                        'companias': 'No encontrado',
                        'proveedor_que_atiende': None,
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
        """Limpiar y validar numero telefonico"""
        numero_limpio = ''.join(c for c in numero if c.isdigit())

        if len(numero_limpio) == 10:
            return numero_limpio
        elif len(numero_limpio) > 10:
            return numero_limpio[-10:]
        else:
            return None

    def leer_archivo(self, archivo: str, columna: str) -> List[str]:
        """Leer numeros de un archivo CSV"""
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
                'duracion',
                'companias',
                'proveedor_que_atiende',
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

            logger.info(f"Resultados guardados en: {archivo_output}")

        except Exception as e:
            logger.error(f"Error al guardar resultados: {e}")

    def imprimir_resumen(self, total_numeros: int, archivo_output: str):
        """Imprimir resumen de consultas"""
        print("\n" + "=" * 70)
        print(" " * 15 + "RESUMEN DE CONSULTAS IFT - VERSION OPTIMIZADA")
        print("=" * 70)
        print(f"  Total de numeros a procesar:    {total_numeros}")
        print(f"  Consultas realizadas:           {self.consultas_realizadas}")
        print(f"  Consultas exitosas:             {self.consultas_exitosas}")
        print(f"  Consultas fallidas/no enc:      {self.consultas_fallidas}")
        if self.consultas_realizadas > 0:
            print(f"  Tasa de exito:                  {(self.consultas_exitosas/self.consultas_realizadas*100):.1f}%")
        print(f"\n  Archivo de resultados:           {archivo_output}")
        print(f"  Log de errores:                 ift_consultas.log")
        print("=" * 70 + "\n")

    def cerrar(self):
        """Cerrar el driver de Selenium"""
        if self.driver:
            self.driver.quit()
            logger.info("Driver cerrado correctamente")


def main():
    """Funcion principal"""
    print("\n" + "=" * 70)
    print(" " * 5 + "CONSULTADOR AUTOMATICO DE NUMERACION IFT - VERSION OPTIMIZADA")
    print("=" * 70)
    print("\n  Script para validar lineas telefonicas (uso legitimo distribuidores)")
    print("  VERSION OPTIMIZADA - Tiempo reducido por consulta\n")

    # Configuracion OPTIMIZADA
    HEADLESS = True
    DELAY = 1.5  # Reducido de 3.0 a 1.5 segundos

    # Archivos
    archivo_input = "numeros_a_consultar.csv"
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archivo_output = f"resultados_{timestamp}.csv"

    print(f"  Configuracion:")
    print(f"  - Modo headless:                {HEADLESS}")
    print(f"  - Delay entre consultas:        {DELAY}s (optimizado)")
    print(f"  - Tiempo aprox. por consulta:   ~3 segundos")
    print(f"  - Archivo entrada:              {archivo_input}")
    print(f"  - Archivo salida:               {archivo_output}")
    print()

    # Verificar archivo de entrada
    if not Path(archivo_input).exists():
        print(f"  ERROR: No se encuentra el archivo '{archivo_input}'")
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

    # Crear instancia
    consultor = IFTConsultaNumeracionOptimizado(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        if not consultor.inicializar_driver():
            print("\nError al inicializar Chrome. Asegurate de tener Chrome instalado")
            return

        if not consultor.cargar_pagina():
            print("\nError al cargar la pagina del IFT")
            return

        print("\n" + "-" * 70)
        print("  Iniciando procesamiento de numeros...")
        print("-" * 70 + "\n")

        import time
        inicio = time.time()
        consultor.procesar_archivo(archivo_input, archivo_output)
        fin = time.time()

        tiempo_total = fin - inicio
        print(f"\n  Tiempo total de procesamiento: {tiempo_total:.1f} segundos ({tiempo_total/60:.1f} minutos)")
        print(f"  Promedio por consulta: {tiempo_total/consultor.consultas_realizadas:.1f} segundos")

    except KeyboardInterrupt:
        print("\n\nProceso interrumpido por el usuario (Ctrl+C)")
    except Exception as e:
        print(f"\nError inesperado: {e}")
        logger.exception("Error en main()")
    finally:
        consultor.cerrar()


if __name__ == "__main__":
    main()
