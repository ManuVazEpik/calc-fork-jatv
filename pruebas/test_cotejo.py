# -*- coding: utf-8 -*-
"""Cálculos del cotejo y PDF de cotización (pestaña Cotejos)."""
from pathlib import Path

import pytest
from pypdf import PdfReader

import cotejo_core


def test_cotejo_persona_fisica():
    (r,) = cotejo_core.construir_resultados([{"tipo": "COTEJO", "paginas": 5, "cantidad": 2}], False)
    assert (r["subtotal_bruto"], r["iva"], r["total"], r["neto"]) == (1038.0, 166.08, 1204.08, 1204.08)
    assert r["ret_iva"] == r["ret_isr"] == 0


def test_cotejo_minimo_una_pagina():
    (r,) = cotejo_core.construir_resultados([{"tipo": "COTEJO", "paginas": 1, "cantidad": 1}], False)
    assert (r["subtotal_bruto"], r["total"]) == (648.0, 751.68)


def test_expedicion_persona_moral_con_descuento_y_desempaste():
    exp, desemp = cotejo_core.construir_resultados(
        [{"tipo": "EXPEDICIÓN", "paginas": 120, "cantidad": 3}], True, 10, 2)
    assert (exp["subtotal_bruto"], exp["subtotal"], exp["iva"], exp["total"]) == (18617.5, 16755.75, 2680.92, 19436.67)
    assert (exp["ret_iva"], exp["ret_isr"], exp["neto"]) == (1787.28, 1675.58, 15973.81)
    assert desemp["tipo"] == "DESEMPASTE"
    assert (desemp["subtotal_bruto"], desemp["subtotal"], desemp["neto"]) == (480.0, 432.0, 411.84)


def test_impuestos_persona_moral():
    i = cotejo_core.calcular_impuestos(1000, True)
    assert i == {"subtotal": 1000, "iva": 160.0, "total": 1160.0,
                 "ret_iva": 106.67, "ret_isr": 100.0, "neto": 953.33}


# ------------------------------------------------------------------ por la API (como la página)

def test_api_totales(api):
    r = api.cotejo_calcular([{"tipo": "COTEJO", "paginas": 5, "cantidad": 2},
                             {"tipo": "EXPEDICIÓN", "paginas": 120, "cantidad": 3}], True, 10, 2)
    assert r["ok"]
    assert len(r["resultados"]) == 3
    assert r["totales"]["bruto"] == round(1038.0 + 18617.5 + 480.0, 2)


@pytest.mark.parametrize("items, descuento, desempastes", [
    ([], 0, 0),
    ([{"tipo": "COTEJO", "paginas": -1, "cantidad": 1}], 0, 0),
    ([{"tipo": "OTRO", "paginas": 5, "cantidad": 1}], 0, 0),
    ([{"tipo": "COTEJO", "paginas": "cinco", "cantidad": 1}], 0, 0),
    ([{"tipo": "COTEJO", "paginas": 5, "cantidad": 1}], 150, 0),
    ([{"tipo": "COTEJO", "paginas": 5, "cantidad": 1}], 0, -2),
])
def test_api_rechaza_datos_invalidos(api, items, descuento, desempastes):
    r = api.cotejo_calcular(items, False, descuento, desempastes)
    assert not r["ok"] and r["error"]


def test_generar_pide_usuario_y_carpeta(api):
    items = [{"tipo": "COTEJO", "paginas": 5, "cantidad": 2}]
    assert "usuario" in api.cotejo_generar(items, False)["error"]
    assert api.fijar_usuario("  ")["ok"] is False
    assert api.fijar_usuario("Usuario Prueba")["ok"]
    assert "carpeta" in api.cotejo_generar(items, False)["error"].lower()


def test_generar_pdf_cotizacion(api, entorno):
    api.fijar_usuario("Usuario Prueba")
    r = api.configurar_carpeta("cotizaciones", "escritorio")
    assert r["ok"] and Path(r["ruta"]).is_dir()
    assert Path(r["ruta"]).parent == entorno.escritorio

    g = api.cotejo_generar([{"tipo": "COTEJO", "paginas": 5, "cantidad": 2}], False)
    assert g["ok"], g
    pdf = Path(g["ruta"])
    assert pdf.exists() and pdf.suffix == ".pdf"
    texto = "".join(p.extract_text() for p in PdfReader(pdf).pages)
    assert "1,204.08" in texto
    assert "COTIZACIÓN" in texto
    # se respalda en la "red" (carpeta temporal en las pruebas)
    assert any(entorno.red.iterdir())


def test_estado(api):
    e = api.estado()
    assert e["ok"] and e["membrete_ok"] and e["dialogos"]
    assert e["tarifa_desempaste"] == cotejo_core.TARIFA_DESEMPASTE_UNIDAD
