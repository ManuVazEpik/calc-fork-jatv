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

La página se abre desde un servidor local propio (suite-notarial/puente_http.py) y llama
a Python con fetch('/api/<método>'); no depende de window.pywebview. pywebview pone la
ventana y los diálogos de Windows.
"""
import logging
import os
import sys
import threading

# Nombre del HTML que se incrusta en el .exe. Debe coincidir EXACTAMENTE con el
# archivo en disco y con la entrada 'datas' de Cotizador_Pro.spec.
HTML = 'Cotizador_ISAI.html'

AQUI = os.path.abspath(os.path.dirname(__file__))
# En modo desarrollo los módulos del cotejo viven en ../suite-notarial.
# Compilado, PyInstaller ya los incrustó (pathex del .spec).
if not getattr(sys, 'frozen', False):
    sys.path.insert(0, os.path.abspath(os.path.join(AQUI, '..', 'suite-notarial')))

DEBUG = '--debug' in sys.argv[1:]
# --autoprueba: abre la ventana, comprueba que la página se conecta con Python y que el
# cálculo funciona, guarda el resultado en Cotizador_autoprueba.json y se cierra sola.
# El código de salida es 0 si todo salió bien. Lo usan las pruebas automáticas del .exe.
AUTOPRUEBA = '--autoprueba' in sys.argv[1:]
REGISTRO = 'Cotizador_registro.log'
RESULTADO_AUTOPRUEBA = 'Cotizador_autoprueba.json'


def carpeta_programa():
    """Junto al .exe, o junto a app.py al correr el .py."""
    return os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else AQUI


def preparar_registro():
    """
    En el .exe no hay consola: los mensajes y errores (de pywebview y del programa) se
    guardan en Cotizador_registro.log junto al .exe. Con --debug también al correr el .py.
    Se llama ANTES de importar webview para que su registro también vaya al archivo.
    """
    if not (getattr(sys, 'frozen', False) or DEBUG or AUTOPRUEBA):
        return
    try:
        f = open(os.path.join(carpeta_programa(), REGISTRO), 'w', encoding='utf-8', buffering=1)
    except Exception:
        return
    if sys.stdout is None:
        sys.stdout = f
    if sys.stderr is None or getattr(sys, 'frozen', False):
        sys.stderr = f
    logging.basicConfig(stream=f, level=logging.DEBUG,
                        format='%(asctime)s %(name)s %(levelname)s: %(message)s')
    log = logging.getLogger('cotizador')

    def sin_atrapar(tipo, valor, tb):
        log.critical('Error no atrapado', exc_info=(tipo, valor, tb))
    sys.excepthook = sin_atrapar
    threading.excepthook = lambda a: log.critical('Error en hilo %s', a.thread, exc_info=(a.exc_type, a.exc_value, a.exc_traceback))
    log.info('Python %s | congelado=%s | %s', sys.version.split()[0], getattr(sys, 'frozen', False), sys.executable)


preparar_registro()

import webview  # noqa: E402
from cotejo_api import CotejoApi  # noqa: E402
from puente_http import PuenteHttp, funciones_publicas  # noqa: E402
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
        funciones = funciones_publicas(self)
        logging.getLogger('cotizador').info('Funciones para la página (%d): %s', len(funciones), ', '.join(funciones))


# JavaScript que se evalúa dentro de la ventana durante la autoprueba
JS_PUENTE = "typeof CT_PUENTE !== 'undefined' && CT_PUENTE !== null && ctApi() === CT_PUENTE"
# Caso de la sección 8 del README: compraventa 3,000,000 (catastral 1,000,000), sin jornada, tablas 2026
JS_CALCULO = ("calcular({perfil:'compraventa', op:3000000, cad:1000000, jor:false, ban:false, cred:0,"
              " av_b:false, gdc:false, ver:'2026'}).total")
TOTAL_ESPERADO = 266676.68


def autoprueba(ventana, limite=60):
    """Corre en un hilo aparte mientras la ventana está abierta (webview.start(func=...))."""
    import json
    import time
    log = logging.getLogger('cotizador')
    res = {'ok': False, 'puente_en_pagina': None, 'calculo_total': None,
           'estado_desde_pagina': None, 'error': None}
    inicio = time.time()
    try:
        if not ventana.events.loaded.wait(limite):
            raise RuntimeError(f'La página no terminó de cargar en {limite} s')
        res['segundos_carga'] = round(time.time() - inicio, 1)
        res['direccion'] = ventana.evaluate_js('location.origin + location.pathname')
        res['puente_en_pagina'] = ventana.evaluate_js(JS_PUENTE)
        res['calculo_total'] = ventana.evaluate_js(JS_CALCULO)
        # Una llamada real de la página a Python, por el mismo camino que usan las pestañas.
        # La respuesta llega como promesa: se deja en una variable y se consulta hasta que aparece.
        ventana.evaluate_js("window.__autoprueba = null; ctApi().sre_estado()"
                            ".then(r => window.__autoprueba = r, e => window.__autoprueba = {error: String(e)})")
        estado, espera = None, time.time()
        while time.time() - espera < 20:
            estado = ventana.evaluate_js('window.__autoprueba')
            if estado:
                break
            time.sleep(0.25)
        res['estado_desde_pagina'] = estado
        res['ok'] = (res['puente_en_pagina'] is True and res['calculo_total'] == TOTAL_ESPERADO
                     and bool(estado and estado.get('ok') and estado.get('plantilla_ok')))
    except Exception as e:
        res['error'] = repr(e)
        log.exception('Autoprueba')
    log.info('Autoprueba: %s', res)
    try:
        with open(os.path.join(carpeta_programa(), RESULTADO_AUTOPRUEBA), 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    except Exception:
        log.exception('No se pudo guardar el resultado de la autoprueba')
    autoprueba.ok = res['ok']
    ventana.destroy()


autoprueba.ok = False


def revisar_pywebview():
    """Avisa en el registro si al .exe le falta la carpeta webview/js (mala compilación)."""
    carpeta_js = os.path.join(os.path.dirname(os.path.abspath(webview.__file__)), 'js')
    if not os.path.isfile(os.path.join(carpeta_js, 'api.js')):
        logging.getLogger('cotizador').critical(
            'Falta %s: el programa se compiló sin los archivos de pywebview. Vuelva a compilar con '
            'Compilar_Actualizacion.bat (actualiza PyInstaller y pywebview).', carpeta_js)
        return False
    return True


def iniciar():
    try:
        from importlib.metadata import version
        version_pw = version('pywebview')
    except Exception:
        version_pw = '?'
    logging.getLogger('cotizador').info('pywebview %s | HTML: %s (existe=%s)', version_pw,
                                        obtener_ruta_html(), os.path.exists(obtener_ruta_html()))
    revisar_pywebview()
    api = Api()
    # La página se sirve desde el puente local; las pestañas llaman a Python por ahí.
    # No se pasa js_api: la página no usa window.pywebview.api.
    puente = PuenteHttp(api, obtener_ruta_html())
    ventana = webview.create_window(
        title='Cotizador Notarial CDMX - Notaría 116',
        url=puente.iniciar(),
        width=1200,
        height=850,
        min_size=(800, 600)
    )
    if AUTOPRUEBA:
        # Si algo se traba, el programa no se queda abierto para siempre
        reloj = threading.Timer(120, lambda: os._exit(2))
        reloj.daemon = True
        reloj.start()
        webview.start(autoprueba, (ventana,), debug=DEBUG)
        sys.exit(0 if autoprueba.ok else 1)
    # --debug: permite abrir las herramientas de desarrollador (clic derecho > Inspeccionar)
    webview.start(debug=DEBUG)


if __name__ == '__main__':
    iniciar()
