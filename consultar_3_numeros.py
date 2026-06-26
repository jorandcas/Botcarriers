#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para consultar 3 numeros de forma individual
Para cada numero: inicia, consulta, cierra
"""

from consulta_ift_optimizado import IFTConsultaNumeracionOptimizado
from datetime import datetime
import time
import csv

# Configuracion
HEADLESS = False  # Visible para ver el proceso
DELAY = 1.5

# Numeros a consultar
NUMEROS = ["7773354612", "5512237348", "2461868437"]

def consultar_numero_individual(numero):
    """Consulta un numero individual: inicia, consulta, cierra"""
    consultor = None
    try:
        print(f"\n  -> Iniciando Chrome para numero: {numero}")
        inicio = time.time()

        # Crear instancia
        consultor = IFTConsultaNumeracionOptimizado(headless=HEADLESS, delay_entre_consultas=DELAY)

        # Inicializar
        if not consultor.inicializar_driver():
            print(f"  [ERROR] No se pudo inicializar Chrome")
            return None

        # Cargar pagina
        if not consultor.cargar_pagina():
            print(f"  [ERROR] No se pudo cargar la pagina")
            return None

        # Consultar (sin recargar porque es la primera)
        resultado = consultor.consultar_numero(numero, recargar=False)

        tiempo = time.time() - inicio

        if resultado:
            resultado['numero_original'] = numero
            resultado['numero_consultado'] = numero
            resultado['estado'] = 'EXITOSO'
            resultado['duracion'] = f"{tiempo:.1f}s"
            resultado['companias'] = '; '.join(resultado['companias']) if resultado['companias'] else 'No disponible'
            print(f"  [OK] Consulta exitosa - Tiempo: {tiempo:.1f}s")
        else:
            resultado = {
                'numero_original': numero,
                'numero_consultado': numero,
                'estado': 'NO_ENCONTRADO',
                'duracion': f"{tiempo:.1f}s",
                'companias': 'No encontrado',
                'proveedor_que_atiende': None,
                'ciudad': 'N/A',
                'mensaje': 'No se encontraron resultados',
                'fecha_consulta': datetime.now().isoformat()
            }
            print(f"  [!] NO ENCONTRADO - Tiempo: {tiempo:.1f}s")

        return resultado

    except Exception as e:
        print(f"  [ERROR] {e}")
        return None
    finally:
        # Cerrar SIEMPRE
        if consultor:
            consultor.cerrar()
            print(f"  [OK] Chrome cerrado")

def main():
    print("\n" + "=" * 70)
    print(" " * 15 + "CONSULTA DE 3 NUMEROS - MODO INDIVIDUAL")
    print("=" * 70)
    print("\n  Estrategia: Para cada numero -> Inicia, Consulta, Cierra")
    print(f"  Numeros a consultar: {', '.join(NUMEROS)}")
    print(f"  Total: {len(NUMEROS)} numeros")
    print()

    resultados = []
    tiempo_total = time.time()

    for idx, numero in enumerate(NUMEROS, 1):
        print("\n" + "-" * 70)
        print(f"  [{idx}/{len(NUMEROS)}] NUMERO: {numero}")
        print("-" * 70)

        resultado = consultar_numero_individual(numero)
        if resultado:
            resultados.append(resultado)

        # Espera entre sesiones (para no saturar)
        if idx < len(NUMEROS):
            print(f"\n  [ESP] Esperando 2 segundos antes de la siguiente sesion...")
            time.sleep(2)

    tiempo_total = time.time() - tiempo_total

    # Mostrar resumen
    print("\n" + "=" * 70)
    print(" " * 20 + "RESUMEN DE CONSULTAS")
    print("=" * 70)

    for r in resultados:
        print(f"\n  Numero: {r['numero_original']}")
        print(f"  Estado: {r['estado']}")
        if r.get('proveedor_que_atiende'):
            print(f"  Proveedor: {r['proveedor_que_atiende']}")
        if r.get('companias') and r['companias'] != 'No encontrado':
            print(f"  Companias: {r['companias']}")

    print(f"\n  Total de numeros: {len(NUMEROS)}")
    print(f"  Exitosas: {sum(1 for r in resultados if r['estado'] == 'EXITOSO')}")
    print(f"  No encontradas: {sum(1 for r in resultados if r['estado'] == 'NO_ENCONTRADO')}")
    print(f"  Tiempo total: {tiempo_total:.1f} segundos ({tiempo_total/60:.1f} minutos)")
    print(f"  Promedio por numero: {tiempo_total/len(NUMEROS):.1f} segundos")

    # Guardar resultados
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archivo_output = f"resultados_3_numeros_{timestamp}.csv"

    try:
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

        with open(archivo_output, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=campo_order, extrasaction='ignore')
            writer.writeheader()
            for resultado in resultados:
                writer.writerow(resultado)

        print(f"\n  Resultados guardados en: {archivo_output}")
    except Exception as e:
        print(f"\n  [ERROR] No se pudieron guardar resultados: {e}")

    print("\n" + "=" * 70 + "\n")

if __name__ == "__main__":
    main()
