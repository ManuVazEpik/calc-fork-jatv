# -*- mode: python ; coding: utf-8 -*-
# Receta de compilación del programa UNIFICADO:
#   Cotizador de ISAI (app.py + Cotizador_ISAI.html) + Cotejador (../suite-notarial).
# Modo carpeta (onedir): el Cotejador necesita sus archivos editables junto al .exe
# (Membrete.pdf, Dias_Inhabiles.txt, config_ruta.txt, OT_config.txt).
# Compilar con Compilar_Actualizacion.bat (copia esos archivos al terminar).

COTEJADOR = '../suite-notarial'

a = Analysis(
    ['app.py'],
    pathex=[COTEJADOR],   # para que PyInstaller encuentre notaria_app y sus módulos
    binaries=[],
    datas=[
        ('Cotizador_ISAI.html', '.'),
        (COTEJADOR + '/icono.ico', '.'),   # ícono de la ventana del Cotejador
    ],
    # app.py importa el cotejador dentro de una función: se declaran explícitamente
    hiddenimports=['notaria_app', 'cotizador_tab', 'cotejo_core', 'ordenes_tab', 'ot_core'],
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
