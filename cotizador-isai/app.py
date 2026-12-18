# -*- coding: utf-8 -*-
"""
COTIZADOR NOTARIAL 116 - Programa principal (un solo .exe).

- Sin argumentos: abre el Cotizador de ISAI (Cotizador_ISAI.html en pywebview).
- Con --cotejador: abre el Cotejador (Suite de cotejos + órdenes de trabajo, Tkinter).

El botón "Cotejos y Órdenes de Trabajo" del cotizador llama a Api.abrir_cotejador(),
que vuelve a lanzar ESTE MISMO programa con --cotejador en un proceso aparte.
Se usan procesos separados porque pywebview y Tkinter necesitan, cada uno, el hilo
principal de su proceso; juntos en uno solo se congelan en Windows.
"""
import os
import subprocess
import sys

# Nombre del HTML que se incrusta en el .exe. Debe coincidir EXACTAMENTE con el
# archivo en disco y con la entrada 'datas' de Cotizador_Pro.spec.
HTML = 'Cotizador_ISAI.html'

ARG_COTEJADOR = '--cotejador'

AQUI = os.path.abspath(os.path.dirname(__file__))
# En modo desarrollo los módulos del cotejador viven en ../suite-notarial.
# Compilado, PyInstaller ya los incrustó (pathex del .spec).
CARPETA_COTEJADOR = os.path.join(AQUI, '..', 'suite-notarial')


def obtener_ruta_html():
    """Localiza el HTML tanto en pruebas como cuando ya está dentro del .exe."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, HTML)
    return os.path.join(AQUI, HTML)


def comando_cotejador():
    """Comando para relanzar este programa en modo cotejador."""
    if getattr(sys, 'frozen', False):
        return [sys.executable, ARG_COTEJADOR]
    return [sys.executable, os.path.abspath(__file__), ARG_COTEJADOR]


class Api:
    """Funciones de Python que el HTML puede llamar con window.pywebview.api.<nombre>()."""

    def __init__(self):
        self._cotejador = None  # proceso del cotejador abierto, si hay uno

    def abrir_cotejador(self):
        if self._cotejador is not None and self._cotejador.poll() is None:
            return {'ok': False, 'mensaje': 'El Cotejador ya está abierto. Búsquelo en la barra de tareas.'}
        try:
            self._cotejador = subprocess.Popen(comando_cotejador(), cwd=os.path.dirname(sys.executable)
                                               if getattr(sys, 'frozen', False) else AQUI)
            return {'ok': True}
        except Exception as e:
            return {'ok': False, 'mensaje': f'No se pudo abrir el Cotejador: {e}'}


def iniciar_cotejador():
    if not getattr(sys, 'frozen', False):
        sys.path.insert(0, os.path.abspath(CARPETA_COTEJADOR))
    import notaria_app
    notaria_app.SuiteNotarial().mainloop()


def iniciar_cotizador():
    import webview
    webview.create_window(
        title='Cotizador Notarial CDMX - Notaría 116',
        url=obtener_ruta_html(),
        js_api=Api(),
        width=1100,
        height=850,
        min_size=(800, 600)
    )
    webview.start()


if __name__ == '__main__':
    if ARG_COTEJADOR in sys.argv[1:]:
        iniciar_cotejador()
    else:
        iniciar_cotizador()
