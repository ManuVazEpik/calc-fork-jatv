# -*- mode: python ; coding: utf-8 -*-
# Receta de compilación del programa UNIFICADO (una sola ventana):
#   app.py + Cotizador_ISAI.html (pestañas ISAI, Cotejos y Órdenes de trabajo)
#   + los módulos de Python del cotejo (../suite-notarial).
# Modo carpeta (onedir): el cotejo necesita sus archivos editables junto al .exe
# (Membrete.pdf, Dias_Inhabiles.txt, config_ruta.txt, OT_config.txt).
# Compilar con Compilar_Actualizacion.bat (copia esos archivos al terminar).

from PyInstaller.utils.hooks import collect_data_files

COTEJADOR = '../suite-notarial'

# pywebview necesita su carpeta webview/js (arma window.pywebview con esos archivos).
# Algunas combinaciones de PyInstaller y pyinstaller-hooks-contrib NO la incluyen: el .exe
# compila sin error pero las pestañas de Python no se conectan ("solo funcionan dentro del
# programa de escritorio"). Por eso se incluye aquí explícitamente.
DATOS_PYWEBVIEW = collect_data_files('webview', subdir='js')
if not any(destino.replace('\\', '/').startswith('webview/js') for _, destino in DATOS_PYWEBVIEW):
    raise SystemExit('No se encontró la carpeta webview/js de pywebview: reinstale con  pip install --upgrade pywebview')

a = Analysis(
    ['app.py'],
    pathex=[COTEJADOR],   # para que PyInstaller encuentre cotejo_api y sus módulos
    binaries=[],
    datas=[
        ('Cotizador_ISAI.html', '.'),
        ('../sre/SRE-2022-084-006-A_plantilla.pdf', 'sre'),   # plantilla en blanco del formato SRE
    ] + DATOS_PYWEBVIEW,
    # app.py agrega ../suite-notarial a la ruta en tiempo de ejecución: se declaran explícitamente
    hiddenimports=['cotejo_api', 'cotejo_core', 'ot_core', 'sre_api', 'sre_core', 'puente_http'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Cotizador_Pro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[COTEJADOR + '/icono.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Cotizador_Pro',
)
