# -*- coding: utf-8 -*-
"""Llenado del formato SRE-2022-084-006-A sobre la plantilla limpia."""
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

import sre_core
from conftest import datos_sre


def texto_pdf(ruta):
    """Texto del PDF con los espacios y saltos de línea juntados en un solo espacio."""
    return " ".join(" ".join(p.extract_text() for p in PdfReader(ruta).pages).split())


def test_plantilla_existe_y_esta_limpia():
    ruta = sre_core.ruta_plantilla()
    assert Path(ruta).exists()
    lector = PdfReader(ruta)
    assert len(lector.pages) == 5   # 3 hojas del formato, anexo e instructivo
    # la plantilla no debe traer datos de nadie: sin autor en los metadatos
    assert not (lector.metadata or {}).get("/Author")


def test_validar_vacio_lista_todos_los_obligatorios():
    errores = sre_core.validar(sre_core.normalizar({}))
    assert len(errores) == len(sre_core.OBLIGATORIOS)


def test_validar_completo():
    assert sre_core.validar(sre_core.normalizar(datos_sre())) == []


def test_generar_pdf(tmp_path):
    salida = tmp_path / "sre.pdf"
    r = sre_core.generar_pdf(datos_sre(), str(salida))
    assert r["ok"], r
    texto = texto_pdf(salida)
    assert "JANE EJEMPLO PRUEBA" in texto              # en mayúsculas por omisión
    assert "Persona Autorizada Número 30" in texto     # autorizados se dejan como se escriben
    assert "COMPRAVENTA 100% (CIEN POR CIENTO)" in texto


def test_generar_sin_mayusculas(tmp_path):
    salida = tmp_path / "sre.pdf"
    assert sre_core.generar_pdf(datos_sre(), str(salida), mayusculas=False)["ok"]
    assert "Jane Ejemplo Prueba" in texto_pdf(salida)


def test_anexo_largo_agrega_hojas(tmp_path):
    colindancias = "\n".join(f"Al Norte en {i}.00 metros con colindancia de prueba {i}" for i in range(1, 150))
    base, largo = tmp_path / "base.pdf", tmp_path / "largo.pdf"
    r1 = sre_core.generar_pdf(datos_sre(), str(base), incluir_anexo=True)
    r2 = sre_core.generar_pdf(datos_sre(anx_colindancias=colindancias), str(largo))
    assert r1["ok"] and r2["ok"]
    assert r2["paginas"] > r1["paginas"]
    assert "colindancia de prueba 149" in texto_pdf(largo).lower()


def test_anexo_forzado_sin_datos(tmp_path):
    """Elegir "incluir anexo: sí" sin capturar nada del anexo deja la hoja en blanco (antes fallaba)."""
    r = sre_core.generar_pdf(datos_sre(), str(tmp_path / "a.pdf"), incluir_anexo=True)
    assert r["ok"] and r["paginas"] == 5


def test_sin_instructivo_tiene_menos_paginas(tmp_path):
    con = sre_core.generar_pdf(datos_sre(), str(tmp_path / "a.pdf"))
    sin = sre_core.generar_pdf(datos_sre(), str(tmp_path / "b.pdf"), incluir_instructivo=False)
    assert sin["paginas"] < con["paginas"]


# ------------------------------------------------------------------ por la API (como la página)

def test_api_flujo_completo(api, dialogos, entorno):
    assert api.sre_estado()["plantilla_ok"]
    assert "carpeta" in api.sre_generar(datos_sre())["errores"][0]
    assert api.sre_configurar_carpeta("escritorio")["ok"]

    assert api.sre_validar({})["ok"] is False
    r = api.sre_generar(datos_sre(), {"mayusculas": True, "anexo": "auto", "instructivo": True})
    assert r["ok"], r
    pdf = Path(r["ruta"])
    assert pdf.exists() and pdf.name.startswith("SRE_Jane_Ejemplo_Prueba_")

    # se guardó la captura y se puede volver a cargar
    capturas = list((entorno.escritorio / "Formatos SRE" / "_capturas").rglob("*.json"))
    assert len(capturas) == 1
    dialogos.json = str(capturas[0])
    c = api.sre_cargar_captura()
    assert c["ok"] and c["datos"]["nombre"] == "Jane Ejemplo Prueba"

    assert api.sre_abrir_carpeta()["ruta"] == str(pdf.parent)


def test_api_rechaza_json_ajeno(api, dialogos, tmp_path):
    ajeno = tmp_path / "otro.json"
    ajeno.write_text(json.dumps({"hola": 1}), encoding="utf-8")
    dialogos.json = str(ajeno)
    assert api.sre_cargar_captura()["ok"] is False


def test_api_predeterminados(api):
    d = datos_sre()
    assert api.sre_guardar_predeterminados(d)["ok"]
    pred = api.sre_estado()["predeterminados"]
    assert pred["dom_calle"] == "Calle Ficticia" and pred["lugar"] == "Ciudad de México"
    assert "nombre" not in pred   # solo se guardan lugar, domicilio y autorizados
