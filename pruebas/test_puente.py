# -*- coding: utf-8 -*-
"""
Puente propio entre la página y Python (suite-notarial/puente_http.py): es lo que usa
el programa para que Cotejos, Órdenes y SRE funcionen aunque window.pywebview no llegue.
"""
import json
import http.client
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from conftest import HTML
from puente_http import PuenteHttp


@pytest.fixture
def puente(api):
    p = PuenteHttp(api, str(HTML), puertos=(0,))
    p.iniciar()
    yield p
    p.detener()


def pedir(puente, metodo, ruta, cuerpo=None, clave=True, host=None):
    c = http.client.HTTPConnection("127.0.0.1", puente.puerto, timeout=10)
    enc = {"Host": host or f"127.0.0.1:{puente.puerto}", "Content-Type": "application/json"}
    if clave:
        enc["X-Clave"] = puente.clave if clave is True else clave
    c.request(metodo, ruta, body=None if cuerpo is None else json.dumps(cuerpo), headers=enc)
    r = c.getresponse()
    datos = r.read()
    c.close()
    return r.status, datos


def test_sirve_la_pagina(puente):
    partes = urlsplit(puente.url())
    assert partes.hostname == "127.0.0.1" and "clave=" in partes.query
    estado, html = pedir(puente, "GET", partes.path)
    assert estado == 200 and b"CT_PUENTE" in html


def test_llama_a_python(puente):
    estado, datos = pedir(puente, "POST", "/api/cotejo_calcular",
                          [[{"tipo": "COTEJO", "paginas": 5, "cantidad": 2}], False, 0, 0])
    assert estado == 200
    assert json.loads(datos)["totales"]["total"] == 1204.08


@pytest.mark.parametrize("ruta, clave, host, esperado", [
    ("/api/estado", "clave-falsa", None, 403),      # otra página web no conoce la clave
    ("/api/estado", False, None, 403),
    ("/api/estado", True, "atacante.com", 403),       # DNS rebinding
    ("/api/_app_dir", True, None, 404),               # métodos privados no
    ("/api/__init__", True, None, 404),
    ("/otra_cosa", True, None, 404),
])
def test_rechaza(puente, ruta, clave, host, esperado):
    estado, _ = pedir(puente, "POST", ruta, [], clave=clave, host=host)
    assert estado == esperado


def test_no_sirve_otros_archivos(puente):
    for ruta in ("/app.py", "/../suite-notarial/cotejo_api.py", "/%2e%2e/README.md"):
        assert pedir(puente, "GET", ruta)[0] == 404


def test_error_de_python_llega_a_la_pagina(puente):
    estado, datos = pedir(puente, "POST", "/api/cotejo_calcular", [])   # faltan argumentos
    assert estado == 500 and "TypeError" in json.loads(datos)["error"]


def test_puerto_ocupado_usa_otro(api):
    a = PuenteHttp(api, str(HTML), puertos=(0,))
    a.iniciar()
    try:
        b = PuenteHttp(api, str(HTML), puertos=(a.puerto, 0))
        b.iniciar()
        assert b.puerto != a.puerto
        b.detener()
    finally:
        a.detener()


@pytest.mark.navegador
def test_pestanas_por_el_puente_sin_pywebview(navegador, puente):
    """La página abierta como en el programa: sin window.pywebview, solo con el puente."""
    ctx = navegador.new_context()
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(puente.url())
    assert page.evaluate("typeof window.pywebview") == "undefined"
    assert page.evaluate("ctApi() === CT_PUENTE")

    page.click("[data-vista=cotejo]")
    page.wait_for_selector("#vista_cotejo .ct-usuario", state="visible", timeout=5000)
    assert not page.is_visible("#ct_sin_escritorio")
    page.fill("#vista_cotejo .ct-usuario-input", "Usuario Prueba")
    page.click("#vista_cotejo .ct-usuario button")
    page.wait_for_selector("#vista_cotejo .ct-contenido", state="visible")
    page.click("text=Usar Escritorio\\Cotizaciones")
    page.fill("#ct_pags", "5")
    page.fill("#ct_cant", "2")
    page.click("text=➕ Agregar documento")
    page.click("text=📄 Generar cotización (PDF)")
    page.wait_for_selector(".ct-resultado")
    assert Path(page.text_content("#ct_resultado code").strip()).exists()

    page.click("[data-vista=sre]")
    page.wait_for_selector("#sre_contenido", state="visible", timeout=5000)
    assert not page.is_visible("#sre_sin_escritorio")
    ctx.close()
    assert not errores
