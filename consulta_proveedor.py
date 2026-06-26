#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para buscar "Proveedor que atiende el numero"
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

# Configuracion
HEADLESS = False
NUMERO = "7773354612"
URL = "https://sns.ift.org.mx:8081/sns-frontend/consulta-numeracion/numeracion-geografica.xhtml"

def main():
    print("\n" + "=" * 70)
    print("  CONSULTANDO NUMERO Y BUSCANDO PROVEEDOR")
    print("=" * 70)
    print(f"\n  Numero: {NUMERO}")
    print()

    # Configurar Chrome
    chrome_options = Options()
    if not HEADLESS:
        print("  Modo: VISIBLE")
    else:
        chrome_options.add_argument('--headless')

    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--window-size=1920,1080')

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    wait = WebDriverWait(driver, 30)

    try:
        print("\n[1] Cargando pagina...")
        driver.get(URL)
        wait.until(EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber")))
        print("[OK] Pagina cargada")
        time.sleep(2)

        print("\n[2] Ingresando numero...")
        campo_numero = wait.until(
            EC.presence_of_element_located((By.ID, "FORM_myform:TXT_NationalNumber"))
        )
        campo_numero.clear()
        campo_numero.send_keys(NUMERO)
        print(f"[OK] Numero ingresado: {NUMERO}")
        time.sleep(2)

        print("\n[3] Haciendo clic en Buscar...")
        # Usar JavaScript para hacer clic (mas robusto)
        driver.execute_script("document.getElementById('FORM_myform:BTN_publicSearch').click();")
        print("[OK] Clic realizado")
        time.sleep(6)

        print("\n[4] Buscando texto 'Proveedor que atiende el numero'...")
        page_source = driver.page_source
        page_text = driver.find_element(By.TAG_NAME, "body").text

        # Buscar el texto especifico
        if "Proveedor que atiende el numero" in page_text or "Proveedor que atiende el número" in page_text:
            print("[OK] Texto encontrado!")

            # Buscar todos los elementos que puedan contener informacion
            print("\n--- CONTENIDO DE LA PAGINA (resumido) ---")

            # Buscar en todos los divs y spans
            try:
                # Buscar el texto especifico y su contexto
                elementos = driver.find_elements(By.XPATH, "//*[contains(text(), 'Proveedor') or contains(text(), 'atiente')]")
                print(f"\nSe encontraron {len(elementos)} elementos con 'Proveedor' o 'atiente'")

                for idx, elem in enumerate(elementos[:10], 1):  # Primeros 10
                    try:
                        texto = elem.text
                        if texto and len(texto) < 200:  # Solo textos cortos
                            print(f"\n  [{idx}] {texto[:100]}")
                    except:
                        pass
            except Exception as e:
                print(f"Error buscando elementos: {e}")

            # Imprimir lineas que contengan palabras clave
            print("\n--- LINEAS CON INFORMACION RELEVANTE ---")
            lineas = page_text.split('\n')
            for linea in lineas:
                linea_limpia = linea.strip()
                if any(palabra in linea_limpia.upper() for palabra in ['PROVEEDOR', 'ATIENDE', 'COMPA', 'TELEFONICA', 'TELCEL', 'AT&T', 'MOVISTAR', 'TELMEX', 'UNIFON', 'MAXCOM']):
                    if linea_limpia and len(linea_limpia) > 3 and len(linea_limpia) < 150:
                        print(f"  {linea_limpia}")

        else:
            print("[!] NO se encontro el texto 'Proveedor que atiende el numero'")
            print("\nBuscando textos alternativos...")

            # Buscar otros textos posibles
            palabras_buscar = ['PROVEEDOR', 'EMPRESA', 'CONCESIONARIO', 'COMPANIA', 'OPERADOR']
            for buscar in palabras_buscar:
                if buscar in page_text.upper():
                    print(f"[OK] Se encontro: {buscar}")

                    # Extraer contexto alrededor
                    idx = page_text.upper().find(buscar)
                    contexto = page_text[max(0, idx-50):idx+100]
                    print(f"  Contexto: ...{contexto}...")

        # Guardar HTML para inspeccionar
        with open('pagina_resultado.html', 'w', encoding='utf-8') as f:
            f.write(page_source)
        print("\n[INFO] HTML guardado en 'pagina_resultado.html'")

        # Esperar para ver la pagina
        print("\n[ESP] Esperando 15 segundos para que veas la pagina...")
        print("     (Puedes inspeccionar la pagina manualmente)")
        time.sleep(15)

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n[CERR] Cerrando navegador...")
        driver.quit()

if __name__ == "__main__":
    main()
