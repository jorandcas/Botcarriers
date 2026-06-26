#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para consultar un único número
"""

from consulta_ift_auto import IFTConsultaNumeracion
from datetime import datetime
import sys

# Configuración
HEADLESS = False  # Ver el navegador trabajar
DELAY = 3.0

# Número a consultar
NUMERO = "7773354612"

def main():
    print("\n" + "=" * 70)
    print(" " * 20 + "CONSULTA INDIVIDUAL IFT")
    print("=" * 70)
    print(f"\n  Número a consultar: {NUMERO}")
    print()

    # Crear instancia
    consultor = IFTConsultaNumeracion(headless=HEADLESS, delay_entre_consultas=DELAY)

    try:
        # Inicializar
        print("  Inicializando Chrome...")
        if not consultor.inicializar_driver():
            print("\n✗ Error al inicializar Chrome")
            return

        # Cargar página
        print("  Cargando página del IFT...")
        if not consultor.cargar_pagina():
            print("\n✗ Error al cargar la página")
            return

        # Consultar número
        print("\n" + "-" * 70)
        print("  Realizando consulta...")
        print("-" * 70 + "\n")

        resultado = consultor.consultar_numero(NUMERO)

        # Mostrar resultados
        print("\n" + "=" * 70)
        print(" " * 20 + "RESULTADO DE LA CONSULTA")
        print("=" * 70 + "\n")

        if resultado:
            print(f"  Número: {NUMERO}")
            print(f"  Estado: EXITOSO")
            if resultado.get('companias'):
                print(f"  Compañías: {', '.join(resultado['companias'])}")
            if resultado.get('ciudad'):
                print(f"  Ciudad: {resultado['ciudad']}")
            if resultado.get('clave_inegi'):
                print(f"  Clave INEGI: {resultado['clave_inegi']}")
            if resultado.get('fecha_consulta'):
                print(f"  Fecha: {resultado['fecha_consulta']}")
        else:
            print(f"  Número: {NUMERO}")
            print(f"  Estado: NO ENCONTRADO")
            print(f"  Mensaje: No se encontraron resultados en el sistema IFT")

        print("\n" + "=" * 70 + "\n")

    except KeyboardInterrupt:
        print("\n\n⚠ Proceso interrumpido")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        consultor.cerrar()

if __name__ == "__main__":
    main()
