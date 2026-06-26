@echo off
chcp 65001 >nul
cls
echo ========================================================================
echo           INSTALADOR - CONSULTADOR DE NUMERACIÓN IFT
echo ========================================================================
echo.

REM Paso 1: Verificar Python
echo [1/4] Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ✗ Python no está instalado
    echo.
    echo Por favor instala Python 3.8+ desde: https://www.python.org/
    echo IMPORTANTE: Marca la opción "Add Python to PATH" durante instalación
    echo.
    pause
    exit /b 1
)
echo ✓ Python encontrado

REM Paso 2: Actualizar pip
echo.
echo [2/4] Actualizando pip...
python -m pip install --upgrade pip --quiet

REM Paso 3: Instalar dependencias
echo.
echo [3/4] Instalando dependencias de Python...
echo Esto puede tardar unos minutos...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ✗ Error al instalar dependencias
    pause
    exit /b 1
)
echo ✓ Dependencias instaladas correctamente

REM Paso 4: Verificar Chrome
echo.
echo [4/4] Verificando Google Chrome...
reg query "HKEY_CURRENT_USER\Software\Google\Chrome\BLBeacon" /v version >nul 2>&1
if errorlevel 1 (
    echo ⚠ Chrome no detectado. Si no está instalado, descárgalo de:
    echo https://www.google.com/chrome/
) else (
    echo ✓ Chrome encontrado
)

echo.
echo ========================================================================
echo                    ¡INSTALACIÓN COMPLETADA!
echo ========================================================================
echo.
echo Siguientes pasos:
echo.
echo 1. Abre el archivo numeros_a_consultar.csv
echo 2. Reemplaza los números de ejemplo con tus números DN
echo 3. Doble clic en EJECUTAR.bat para comenzar
echo.
echo O también puedes ejecutar: python consulta_ift.py
echo.
echo ========================================================================
pause
