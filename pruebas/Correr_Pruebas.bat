@echo off
chcp 65001 >nul
REM Corre todas las pruebas automaticas. Se puede abrir con doble clic.
cd /d "%~dp0"
title Pruebas automaticas - Cotizador Notarial 116
echo ============================================================
echo   PRUEBAS AUTOMATICAS - COTIZADOR NOTARIAL 116
echo ============================================================
echo.

set "PYCMD="
py -3 --version >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD ( python --version >nul 2>&1 && set "PYCMD=python" )
if not defined PYCMD ( python3 --version >nul 2>&1 && set "PYCMD=python3" )
if not defined PYCMD (
    echo ERROR: No se encontro Python instalado.
    pause
    exit /b 1
)
%PYCMD% --version

echo [1/3] Instalando lo necesario para las pruebas (la primera vez tarda unos minutos)...
%PYCMD% -m pip install --quiet -r requirements-pruebas.txt
if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias. Revisa tu conexion a internet.
    pause
    exit /b 1
)
echo [2/3] Instalando el navegador de pruebas (Chromium)...
%PYCMD% -m playwright install chromium
if errorlevel 1 echo AVISO: No se instalo Chromium; las pruebas de la pagina se omitiran.

echo [3/3] Corriendo las pruebas...
echo   (La ventana del Cotizador se abre y se cierra sola: es parte de la prueba.)
echo.
%PYCMD% -m pytest -v %*
set "RESULTADO=%errorlevel%"
echo.
if "%RESULTADO%"=="0" (
    echo ============================================================
    echo   TODAS LAS PRUEBAS PASARON
    echo ============================================================
) else (
    echo ============================================================
    echo   ALGUNA PRUEBA FALLO: revisa los renglones FAILED de arriba.
    echo ============================================================
)
pause
exit /b %RESULTADO%
