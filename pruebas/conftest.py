# -*- coding: utf-8 -*-
"""
Preparación común de las pruebas.

Cada prueba corre en una carpeta temporal propia: ahí quedan los archivos de
configuración (config_ruta.txt, OT_config.txt, SRE_config.txt...), el "Escritorio"
y los PDF generados. Así las pruebas nunca tocan la configuración real de la
oficina, nunca copian nada a la unidad de red N:\\ y nunca abren ni imprimen PDFs.
"""
import os
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SUITE = RAIZ / "suite-notarial"
HTML = RAIZ / "cotizador-isai" / "Cotizador_ISAI.html"
sys.path.insert(0, str(SUITE))

import cotejo_api  # noqa: E402
import cotejo_core  # noqa: E402
import ot_core  # noqa: E402


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    """Carpeta del programa, casa del usuario y red: todo dentro de tmp_path."""
    app = tmp_path / "programa"
    casa = tmp_path / "casa"
    red = tmp_path / "red"
    for d in (app, casa / "Desktop", red):
        d.mkdir(parents=True)
    shutil.copy(SUITE / "Membrete.pdf", app)
    shutil.copy(SUITE / "Dias_Inhabiles.txt", app)

    monkeypatch.setattr(cotejo_core, "obtener_dir_app", lambda: str(app))
    monkeypatch.setenv("HOME", str(casa))          # Path.home() en Linux/Mac
    monkeypatch.setenv("USERPROFILE", str(casa))   # Path.home() en Windows
    monkeypatch.setattr(cotejo_core, "RUTA_RESPALDO_RED", str(red))
    monkeypatch.setattr(ot_core, "NETWORK_BACKUP_DIR", str(red))

    abiertos, impresos = [], []

    def abrir(ruta):
        abiertos.append(ruta)
        return True

    def imprimir(ruta):
        impresos.append(str(ruta))
        return True
    monkeypatch.setattr(cotejo_core, "abrir_pdf", abrir)
    monkeypatch.setattr(cotejo_core, "imprimir_pdf", imprimir)
    monkeypatch.setattr(ot_core, "print_pdf_windows", imprimir)
    monkeypatch.setattr(cotejo_api, "_abrir_carpeta", abrir)

    class Entorno:
        pass
    e = Entorno()
    e.app, e.casa, e.red, e.escritorio = app, casa, red, casa / "Desktop"
    e.abiertos, e.impresos = abiertos, impresos
    return e


class Dialogos:
    """Sustituye los diálogos nativos de Windows: la prueba decide qué "elige" el usuario."""

    def __init__(self, base: Path):
        self.carpeta = str(base / "Elegida")
        self.pdfs = []
        self.json = None

    def elegir_carpeta(self, titulo=""):
        return self.carpeta

    def elegir_pdfs(self):
        return list(self.pdfs)

    def elegir_json(self, inicio=""):
        return self.json


@pytest.fixture
def dialogos(tmp_path):
    return Dialogos(tmp_path)


@pytest.fixture
def api(dialogos):
    """La misma clase que usa app.py (CotejoApi + SreApi), con diálogos simulados."""
    from sre_api import SreApi

    class Api(cotejo_api.CotejoApi, SreApi):
        pass
    a = Api(elegir_carpeta=dialogos.elegir_carpeta, elegir_pdfs=dialogos.elegir_pdfs)
    a._elegir_json = dialogos.elegir_json
    return a


def datos_sre(**cambios):
    """Datos ficticios completos para el formato SRE (ninguno es de un cliente real)."""
    d = {
        "fecha": "2026-11-05", "lugar": "Ciudad de México",
        "nombre": "Jane Ejemplo Prueba", "nacionalidad": "Canadiense",
        "calidad_migratoria": "Residente permanente", "documento": "PRUEBA0001",
        "dom_calle": "Calle Ficticia", "dom_num_ext": "10", "dom_num_int": "2",
        "dom_colonia": "Centro", "dom_municipio": "Cuauhtémoc", "dom_cp": "06000",
        "dom_estado": "Ciudad de México",
        "autorizados": ", ".join(f"Persona Autorizada Número {i}" for i in range(1, 31)) + ".",
        "inm_calle": "Avenida Inventada", "inm_num_ext": "123", "inm_num_int": "Depto 4",
        "inm_colonia": "Del Valle", "inm_municipio": "Benito Juárez", "inm_estado": "Ciudad de México",
        "inm_cp": "03100", "inm_superficie": "80.00 m2",
        "descripcion": "Departamento de prueba en el edificio ficticio, con un cajón de estacionamiento.",
        "forma": "Compraventa 100% (cien por ciento)",
        "medidas": "Al Norte en 8.00 metros con vacío\nAl Sur en 8.00 metros con pasillo\n"
                   "Al Este en 10.00 metros con departamento 3\nAl Oeste en 10.00 metros con vacío",
    }
    d.update(cambios)
    return d


# ------------------------------------------------------------------ navegador (Playwright)

@pytest.fixture(scope="session")
def navegador():
    """Chromium sin ventana. Si Playwright no está instalado, las pruebas de la página se omiten."""
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            # CHROMIUM_RUTA: usar un Chromium/Chrome ya instalado en lugar del de Playwright
            b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_RUTA") or None)
        except Exception as e:  # falta el navegador: python -m playwright install chromium
            pytest.skip(f"No se pudo abrir Chromium ({e}). Ejecute: python -m playwright install chromium")
        yield b
        b.close()


class Pagina:
    """Página abierta + errores de JavaScript + mensajes alert/confirm que aparecieron."""

    def __init__(self, page):
        self.page = page
        self.errores_js = []
        self.dialogos = []
        page.on("pageerror", lambda e: self.errores_js.append(str(e)))

        def aceptar(d):
            self.dialogos.append(d.message)
            d.accept()
        page.on("dialog", aceptar)

    def esperar_dialogo(self, segundos=5):
        """Devuelve el siguiente mensaje alert/confirm (espera a que aparezca)."""
        for _ in range(segundos * 10):
            if self.dialogos:
                return self.dialogos.pop(0)
            self.page.wait_for_timeout(100)
        raise AssertionError("No apareció el mensaje esperado")

    def abrir(self):
        self.page.goto(HTML.as_uri())
        return self.page


@pytest.fixture
def pagina(navegador):
    """El HTML tal cual, como si se abriera en un navegador normal (sin Python)."""
    ctx = navegador.new_context(viewport={"width": 1300, "height": 900})
    p = Pagina(ctx.new_page())
    yield p
    ctx.close()
    assert not p.errores_js, f"Errores de JavaScript: {p.errores_js}"


@pytest.fixture
def pagina_con_python(navegador, api):
    """
    El HTML conectado a la API de Python real (la misma que usa app.py), igual que en
    el programa de escritorio: window.pywebview.api.<método>() llama al método de Python.
    """
    ctx = navegador.new_context(viewport={"width": 1300, "height": 900})
    page = ctx.new_page()

    def llamar(metodo, argumentos):
        if metodo.startswith("_"):
            raise AttributeError(metodo)
        return getattr(api, metodo)(*argumentos)
    page.expose_function("__python", llamar)
    page.add_init_script("""
        window.pywebview = { api: new Proxy({}, { get: (_, m) => (...a) => window.__python(m, a) }) };
        window.dispatchEvent(new CustomEvent('pywebviewready'));
    """)
    p = Pagina(page)
    p.api = api
    yield p
    ctx.close()
    assert not p.errores_js, f"Errores de JavaScript: {p.errores_js}"
