# -*- coding: utf-8 -*-
"""
El programa de escritorio de verdad (ventana pywebview), con la opción --autoprueba:
abre la ventana, revisa que la página se conecte con Python y que el cálculo funcione,
y se cierra sola. Es la prueba que detecta el aviso "solo funcionan dentro del programa
de escritorio" cuando la página no logra hablar con Python.

- Siempre se prueba app.py.
- Si existe cotizador-isai/dist/Cotizador_Pro/Cotizador_Pro.exe (después de compilar),
  también se prueba el .exe. Otra ruta se puede indicar con la variable COTIZADOR_EXE.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import RAIZ

pytestmark = pytest.mark.programa

CARPETA = RAIZ / "cotizador-isai"
EXE = Path(os.environ.get("COTIZADOR_EXE") or CARPETA / "dist" / "Cotizador_Pro" / "Cotizador_Pro.exe")


def hay_pantalla():
    return sys.platform.startswith("win") or sys.platform == "darwin" or bool(os.environ.get("DISPLAY"))


def correr(comando, carpeta_resultado):
    resultado = carpeta_resultado / "Cotizador_autoprueba.json"
    resultado.unlink(missing_ok=True)
    env = dict(os.environ, QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox")
    proc = subprocess.run(comando, cwd=carpeta_resultado, env=env, timeout=180,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert resultado.exists(), (
        f"El programa no dejó {resultado.name} (código {proc.returncode}). "
        f"Revise {carpeta_resultado / 'Cotizador_registro.log'}\n" + proc.stdout.decode(errors="replace")[-3000:])
    datos = json.loads(resultado.read_text(encoding="utf-8"))
    resultado.unlink()
    return proc.returncode, datos


def revisar(codigo, datos):
    assert datos["puente_en_pagina"] is True, f"La página no usa el puente local: {datos}"
    assert datos["calculo_total"] == 266676.68, datos
    assert datos["estado_desde_pagina"] and datos["estado_desde_pagina"].get("plantilla_ok"), datos
    assert datos["ok"] and codigo == 0, datos


@pytest.mark.skipif(not hay_pantalla(), reason="Sin pantalla (en Linux use xvfb-run)")
def test_app_py():
    pytest.importorskip("webview")
    revisar(*correr([sys.executable, str(CARPETA / "app.py"), "--autoprueba"], CARPETA))


@pytest.mark.skipif(not EXE.exists(), reason=f"No hay programa compilado en {EXE}")
@pytest.mark.skipif(not hay_pantalla(), reason="Sin pantalla (en Linux use xvfb-run)")
def test_exe_compilado():
    # Sin webview/js pywebview no funciona dentro del .exe (pasaba con PyInstaller 6.9 y su
    # pyinstaller-hooks-contrib de entonces): la receta .spec ahora la incluye siempre.
    assert list(EXE.parent.rglob("webview/js/api.js")), "Al .exe le falta la carpeta webview/js de pywebview"
    revisar(*correr([str(EXE), "--autoprueba"], EXE.parent))
