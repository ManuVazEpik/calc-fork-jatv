# -*- coding: utf-8 -*-
"""Órdenes de trabajo: se leen los PDF de cotización y se arma la orden sobre el membrete."""
from pathlib import Path

import pytest
from pypdf import PdfReader


@pytest.fixture
def cotizacion(api):
    """Genera una cotización real (como desde la pestaña Cotejos) y deja configuradas las carpetas."""
    api.fijar_usuario("Usuario Prueba")
    api.configurar_carpeta("cotizaciones", "escritorio")
    api.configurar_carpeta("ordenes", "escritorio")
    g = api.cotejo_generar([{"tipo": "COTEJO", "paginas": 5, "cantidad": 2},
                            {"tipo": "EXPEDICIÓN", "paginas": 4, "cantidad": 1}], False)
    assert g["ok"], g
    return g["ruta"]


def fila(ruta, **cambios):
    f = {"pdf": ruta, "compareciente": "Compareciente Prueba", "otorgante": "Otorgante Prueba",
         "factura": True, "rfc": "XAXX010101000", "descuento": None, "detalle": "Cotejo de prueba"}
    f.update(cambios)
    return f


def test_generar_orden(api, cotizacion, entorno):
    r = api.ordenes_generar([fila(cotizacion)])
    assert r["ok"] and r["exitos"] == 1 and r["errores"] == 0, r
    salida = Path(r["resultados"][0]["salida"])
    assert salida.exists()
    lector = PdfReader(salida)
    texto = "".join(p.extract_text() for p in lector.pages)
    for esperado in ("Compareciente Prueba", "Otorgante Prueba", "XAXX010101000", "Cotejo de prueba"):
        assert esperado in texto
    assert r["resultados"][0]["fecha_prevista"]
    # imprimir las últimas: se manda a la impresora (simulada) la orden recién hecha
    assert api.ordenes_imprimir_ultimas()["ok"]
    assert str(salida) in entorno.impresos


def test_orden_con_descuento_y_reexpedicion(api, cotizacion):
    r = api.ordenes_generar([fila(cotizacion, descuento=10, factura=False, rfc="")], True)
    assert r["exitos"] == 1, r


@pytest.mark.parametrize("cambio, mensaje", [
    ({"compareciente": ""}, "Compareciente"),
    ({"otorgante": " "}, "Otorgante"),
    ({"detalle": ""}, "Detalle"),
    ({"rfc": ""}, "RFC"),
    ({"descuento": 150}, "descuento"),
    ({"pdf": "no_existe.pdf"}, "No se encontró"),
])
def test_validaciones(api, cotizacion, cambio, mensaje):
    r = api.ordenes_generar([fila(cotizacion, **cambio)])
    assert not r["ok"] and mensaje in r["error"]


def test_sin_carpeta_o_sin_filas(api):
    api.fijar_usuario("Usuario Prueba")
    assert "Órdenes" in api.ordenes_generar([])["error"]
    api.configurar_carpeta("ordenes", "escritorio")
    assert "PDF" in api.ordenes_generar([])["error"]


def test_elegir_pdfs_descarta_inexistentes(api, dialogos, cotizacion):
    dialogos.pdfs = [cotizacion, "/no/existe.pdf"]
    assert api.ordenes_elegir_pdfs()["rutas"] == [cotizacion]


def test_carpeta_elegida_con_dialogo(api, dialogos):
    r = api.configurar_carpeta("ordenes", "elegir")
    assert r["ok"] and r["ruta"] == dialogos.carpeta
    assert api.estado()["carpeta_ordenes"] == dialogos.carpeta
    dialogos.carpeta = None
    assert api.configurar_carpeta("ordenes", "elegir").get("cancelado")
