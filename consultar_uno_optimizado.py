#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para consultar un numero - VERSION OPTIMIZADA
"""

from consulta_ift_optimizado import IFTConsultaNumeracionOptimizado
from datetime import datetime
import time

# Configuracion
HEADLESS = False  # Visible para ver la diferencia de velocidad
DELAY = 1.5  # Optimizado

# Numero a consultar
NUMERO = "7773354612"

def main():
    print("\n" + "=" * 70)
    print(" " * 15 + "CONSULTA IFT - VERSION OPTIMIZADA")
    print("=" * 70)
    print(f"\n  Numero a consultar: {NUMERO}")
    print(f"  Delay entre consultas: {DELAY}s (optimizado)")
    print(f"  Tiempo estimado por consulta: ~3 segundos")
    print()

    # Crear instancia
    consultor = IFTConsultaNumeracionOptimizado(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        # Inicializar
        print("  [1/4] Inicializando Chrome...")
        inicio = time.time()
        if not consultor.inicializar_driver():
            print("\n[ERROR] Error al inicializar Chrome")
            return
        print(f"  [OK] Chrome inicializado ({time.time()-inicio:.1f}s)")

        # Cargar pagina
        print("  [2/4] Cargando pagina del IFT...")
        inicio = time.time()
        if not consultor.cargar_pagina():
            print("\n[ERROR] Error al cargar la pagina")
            return
        print(f"  [OK] Pagina cargada ({time.time()-inicio:.1f}s)")

        # Consultar numero
        print("\n  [3/4] Realizando consulta...")
        print("  [ESP] Cronometrando tiempo de consulta...")
        print("-" * 70)

        inicio = time.time()
        resultado = consultor.consultar_numero(NUMERO)
        tiempoConsulta = time.time() - inicio

        # Mostrar resultados
        print("\n  [4/4] RESULTADO:")
        print("=" * 70)

        if resultado:
            print("\n[OK] ENCONTRADO:")
            print(f"  Numero: {NUMERO}")
            print(f"  PROVEEDOR: {resultado.get('proveedor_que_atiende', 'N/A')}")
            print(f"  Tiempo de consulta: {tiempoConsulta:.1f} segundos")
        else:
            print("\n[ERROR] NO ENCONTRADO")
            print(f"  Tiempo de consulta: {tiempoConsulta:.1f} segundos")

        print("\n" + "=" * 70 + "\n")

    except KeyboardInterrupt:
        print("\n\n[INT] Proceso interrumpido")
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("  Cerrando navegador...")
        consultor.cerrar()

if __name__ == "__main__":
    main()
