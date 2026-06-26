@echo off
chcp 65001 >nul
cls
echo ========================================================================
echo              CONSULTADOR DE NUMERACIÓN IFT - SNS
echo ========================================================================
echo.
echo Iniciando script de consulta...
echo.

REM Verificar que Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no está instalado o no está en PATH
    echo.
    echo Por favor:
    echo 1. Instala Python 3.8+ desde https://www.python.org/
    echo 2. Asegúrate de marcar "Add Python to PATH" durante la instalación
    echo.
    pause
    exit /b 1
)

REM Verificar que existen las dependencias
python -c "import selenium" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias...
    echo.
    pip install -r requirements.txt
    echo.
)

REM Verificar que existe el archivo de entrada
if not exist "numeros_a_consultar.csv" (
    echo.
    echo ADVERTENCIA: No existe el archivo numeros_a_consultar.csv
    echo Se usará el archivo de ejemplo...
    echo.
)

REM Ejecutar el script
python consulta_ift.py

echo.
echo ========================================================================
echo Proceso terminado. Presiona cualquier tecla para salir...
pause >nul
