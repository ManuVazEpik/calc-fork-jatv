# -*- coding: utf-8 -*-
"""
COTIZADOR NOTARIAL 116 - Programa principal (un solo .exe, una sola ventana).

Abre Cotizador_ISAI.html en pywebview. La página tiene cuatro pestañas:
  - Cotizador ISAI (todo en JavaScript, dentro del HTML).
  - Cotejos y Órdenes de trabajo: la página llama a Python con
    window.pywebview.api.<método>(); los métodos están en
    suite-notarial/cotejo_api.py, que usa cotejo_core.py y ot_core.py
    para los cálculos y para crear los PDF.
  - SRE: llenado del formato SRE-2022-084-006-A; métodos en
    suite-notarial/sre_api.py, que usa sre_core.py y la plantilla de ../sre.
"""
import os
import sys

# Nombre del HTML que se incrusta en el .exe. Debe coincidir EXACTAMENTE con el
# archivo en disco y con la entrada 'datas' de Cotizador_Pro.spec.
HTML = 'Cotizador_ISAI.html'

AQUI = os.path.abspath(os.path.dirname(__file__))
# En modo desarrollo los módulos del cotejo viven en ../suite-notarial.
# Compilado, PyInstaller ya los incrustó (pathex del .spec).
if not getattr(sys, 'frozen', False):
    sys.path.insert(0, os.path.abspath(os.path.join(AQUI, '..', 'suite-notarial')))

import webview  # noqa: E402
from cotejo_api import CotejoApi  # noqa: E402
from sre_api import SreApi  # noqa: E402


def obtener_ruta_html():
    """Localiza el HTML tanto en pruebas como cuando ya está dentro del .exe."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, HTML)
    return os.path.join(AQUI, HTML)


def _ventana():
    return webview.windows[0] if webview.windows else None


def elegir_carpeta(titulo):
    """Diálogo nativo para elegir carpeta. Devuelve la ruta o None si se cancela."""
    v = _ventana()
    if v is None:
        return None
    r = v.create_file_dialog(webview.FOLDER_DIALOG, directory=os.path.expanduser('~'))
    if not r:
        return None
    return r[0] if isinstance(r, (list, tuple)) else r


def elegir_pdfs():
    """Diálogo nativo para elegir uno o varios PDF de cotización."""
    v = _ventana()
    if v is None:
        return []
    r = v.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True,
                             file_types=('PDF (*.pdf)',))
    return list(r) if r else []


def elegir_json(carpeta_inicial=''):
    """Diálogo nativo para abrir una captura guardada del formato SRE (.json)."""
    v = _ventana()
    if v is None:
        return None
    inicio = carpeta_inicial if carpeta_inicial and os.path.isdir(carpeta_inicial) else os.path.expanduser('~')
    r = v.create_file_dialog(webview.OPEN_DIALOG, directory=inicio,
                             file_types=('Captura SRE (*.json)',))
    if not r:
        return None
    return r[0] if isinstance(r, (list, tuple)) else r


class Api(CotejoApi, SreApi):
    """Lo que el HTML puede llamar con window.pywebview.api.<nombre>(): ver cotejo_api.py y sre_api.py."""

    def __init__(self):
        super().__init__(elegir_carpeta=elegir_carpeta, elegir_pdfs=elegir_pdfs)
        self._elegir_json = elegir_json


def iniciar():
    webview.create_window(
        title='Cotizador Notarial CDMX - Notaría 116',
        url=obtener_ruta_html(),
        js_api=Api(),
        width=1200,
        height=850,
        min_size=(800, 600)
    )
    webview.start()


if __name__ == '__main__':
    iniciar()
