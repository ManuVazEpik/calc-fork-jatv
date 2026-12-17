# -*- mode: python ; coding: utf-8 -*-
# SuiteNotarial.spec
# Compila la aplicación unificada (Cotizador + Órdenes) en MODO CARPETA
# (--onedir) para apertura instantánea, con el ícono institucional.
#
# NOTAS:
# - console=False es CORRECTO aquí porque la suite es 100% GUI (Tkinter).
#   (En el antiguo cotejo.spec era un error: Cotejo.py usaba input() de consola).
# - icono.ico va en 'datas' para que la VENTANA muestre el logo en tiempo de
#   ejecución (via sys._MEIPASS), y en 'icon=' para que el ARCHIVO .exe lo muestre.
# - Membrete.pdf y Dias_Inhabiles.txt NO se empaquetan: viven JUNTO al .exe
#   para que el personal pueda editarlos/reemplazarlos sin recompilar.

a = Analysis(
    ['notaria_app.py'],
    pathex=[],
    binaries=[],
    datas=[('icono.ico', '.')],
    hiddenimports=[],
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
    name='SuiteNotarial',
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
    icon=['icono.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SuiteNotarial',
)
