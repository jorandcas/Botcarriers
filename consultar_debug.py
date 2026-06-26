#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para consultar un número con modo DEBUG visible
"""

from consulta_ift_auto import IFTConsultaNumeracion
from datetime import datetime
import sys
import time

# Configuración
HEADLESS = False  # Ver el navegador trabajar
DELAY = 3.0

# Número a consultar
NUMERO = "7773354612"

def main():
    print("\n" + "=" * 70)
    print(" " * 15 + "CONSULTA INDIVIDUAL IFT - MODO DEBUG")
    print("=" * 70)
    print(f"\n  Numero a consultar: {NUMERO}")
    print(f"  Modo: VISIBLE (veras el navegador trabajar)")
    print()

    # Crear instancia
    consultor = IFTConsultaNumeracion(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        # Inicializar
        print("  [1/4] Inicializando Chrome...")
        if not consultor.inicializar_driver():
            print("\n[ERROR] Error al inicializar Chrome")
            return
        print("  [OK] Chrome inicializado")

        # Cargar página
        print("  [2/4] Cargando pagina del IFT...")
        if not consultor.cargar_pagina():
            print("\n[ERROR] Error al cargar la pagina")
            return
        print("  [OK] Pagina cargada")

        # Esperar un poco más para ver la página
        print("\n  [ESP] Esperando 5 segundos para ver la pagina...")
        time.sleep(5)

        # Consultar número
        print("\n  [3/4] Realizando consulta...")
        print("  [ESP] El navegador se vera trabajar...")
        print("-" * 70)

        resultado = consultor.consultar_numero(NUMERO)

        # Mostrar resultados
        print("\n  [4/4] RESULTADO:")
        print("=" * 70)

        if resultado:
            print("\n[OK] ENCONTRADO - Informacion completa:")
            print(f"  Numero: {NUMERO}")
            print(f"  Estado: EXITOSO")
            if resultado.get('companias'):
                print(f"  Companias: {resultado['companias']}")
                for c in resultado['companias']:
                    print(f"    - {c}")
            if resultado.get('ciudad'):
                print(f"  Ciudad: {resultado['ciudad']}")
            if resultado.get('estado_geo'):
                print(f"  Estado: {resultado['estado_geo']}")
            if resultado.get('zona'):
                print(f"  Zona: {resultado['zona']}")
            if resultado.get('nir'):
                print(f"  NIR: {resultado['nir']}")
            if resultado.get('clave_inegi'):
                print(f"  Clave INEGI: {resultado['clave_inegi']}")
            print(f"\n  Diccionario completo de resultados:")
            for key, value in resultado.items():
                print(f"    {key}: {value}")
        else:
            print("\n[ERROR] NO ENCONTRADO - El sistema no arrojo resultados")
            print(f"  Numero: {NUMERO}")
            print(f"  Estado: NO_ENCONTRADO")
            print("\n  [ESP] Esperando 10 segundos para que veas la pagina...")
            time.sleep(10)

        print("\n" + "=" * 70 + "\n")

    except KeyboardInterrupt:
        print("\n\n[INT] Proceso interrumpido")
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n  Cerrando navegador...")
        consultor.cerrar()

if __name__ == "__main__":
    main()
