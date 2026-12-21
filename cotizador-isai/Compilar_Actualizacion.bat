@echo off
chcp 65001 >nul
REM Trabajar siempre desde la carpeta del .bat (cotizador-isai), aunque se ejecute desde otro lugar
cd /d "%~dp0"
title Compilador - Cotizador Notarial 116
echo ============================================================
echo   COMPILANDO COTIZADOR NOTARIAL 116 (Cotizador ISAI + Cotejos + Ordenes)
echo ============================================================
echo.

REM 0. Detectar el comando de Python disponible en esta computadora.
REM    (pip y pyinstaller se invocan como modulos: no dependen del PATH)
set "PYCMD="
py -3 --version >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD ( python --version >nul 2>&1 && set "PYCMD=python" )
if not defined PYCMD ( python3 --version >nul 2>&1 && set "PYCMD=python3" )
if not defined PYCMD (
    echo ERROR: No se encontro Python instalado.
    echo Instala Python desde https://www.python.org/downloads/
    echo y durante la instalacion MARCA la casilla "Add python.exe to PATH".
    pause
    exit /b 1
)
echo Usando interprete: %PYCMD%
%PYCMD% --version

REM Python 3.9 o mas nuevo es obligatorio; se recomienda 3.12.
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
if errorlevel 1 (
    echo ERROR: Esta version de Python es muy antigua. Se necesita Python 3.9 o mas nuevo.
    echo Instala Python 3.12 desde https://www.python.org/downloads/
    pause
    exit /b 1
)
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
    echo AVISO: Python 3.9 ya no recibe actualizaciones. Funciona, pero se recomienda instalar Python 3.12.
)
echo.

REM 1. Verificar/instalar dependencias
echo [1/4] Verificando dependencias...
%PYCMD% -m pip install --quiet --upgrade pip
REM reportlab se fija en la serie 4: la 5.1.0 dice aceptar Python 3.9 pero al abrir exige 3.10
REM ("reportlab requires 3.10+"). La serie 4 funciona de Python 3.7 a 3.13 y da los mismos PDF.
%PYCMD% -m pip install --quiet pyinstaller pywebview fpdf pypdf "reportlab>=4,<5" pdfplumber
if errorlevel 1 (
    echo ERROR: No se pudieron instalar dependencias. Revisa tu conexion a internet.
    pause
    exit /b 1
)

REM 2. Compilar usando el .spec (modo carpeta, con icono)
echo [2/4] Compilando con PyInstaller (esto tarda 30-60 seg)...
%PYCMD% -m PyInstaller --clean --noconfirm Cotizador_Pro.spec
if errorlevel 1 (
    echo ERROR: Fallo la compilacion. Revisa los mensajes de arriba.
    pause
    exit /b 1
)

REM 3. Copiar archivos externos editables junto al .exe
echo [3/4] Copiando Membrete.pdf y Dias_Inhabiles.txt...
copy /Y "..\suite-notarial\Membrete.pdf" "dist\Cotizador_Pro\" >nul 2>&1
copy /Y "..\suite-notarial\Dias_Inhabiles.txt" "dist\Cotizador_Pro\" >nul 2>&1

REM 4. Limpiar temporales
echo [4/4] Limpiando archivos temporales...
rmdir /S /Q build >nul 2>&1

echo.
echo ============================================================
echo   EXITO. Tu programa actualizado esta en:  cotizador-isai\dist\Cotizador_Pro\
echo   Copia esa CARPETA COMPLETA a las computadoras de la oficina.
echo ============================================================
pause