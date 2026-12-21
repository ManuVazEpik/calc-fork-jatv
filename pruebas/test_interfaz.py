# -*- coding: utf-8 -*-
"""
La página completa, usada como la usaría alguien de la oficina: se escriben datos,
se presionan botones y se revisa lo que aparece. Las pestañas Cotejos, Órdenes y
SRE quedan conectadas a la API de Python real, igual que en Cotizador_Pro.exe.
"""
from pathlib import Path

import pytest

from conftest import datos_sre

pytestmark = pytest.mark.navegador


# ------------------------------------------------------------------ Cotizador ISAI

def test_isai_cotiza_desde_la_pantalla(pagina):
    page = pagina.abrir()
    page.click("[data-perfil=compraventa]")
    page.uncheck("#banco_chk")
    page.select_option("#ver_select", "2026")
    page.fill("#inm_input", "Inmueble de prueba")
    page.fill("#op_input", "3000000")
    page.fill("#cad_input", "1000000")
    page.uncheck("#jornada_chk")
    page.click("button[onclick='on_add()']")
    assert page.text_content("#queue_count").strip().startswith("1")
    page.click("button[onclick='on_calc()']")
    salida = " ".join(page.text_content("#salida").split())
    # caso del README: compraventa de 3,000,000 (catastral 1,000,000) sin jornada notarial
    assert "$155,322.32" in salida         # ISAI
    assert "$25,098.00" in salida          # Derechos del Registro Público
    assert "$12,565.00" in salida          # Avalúo


def test_sin_programa_de_escritorio_avisa(pagina):
    """En un navegador normal las pestañas de Python lo dicen en lugar de quedarse en blanco."""
    page = pagina.abrir()
    for vista, aviso in (("cotejo", "#ct_sin_escritorio"), ("sre", "#sre_sin_escritorio")):
        page.click(f"[data-vista={vista}]")
        page.wait_for_selector(aviso, state="visible", timeout=10000)
        assert "programa de escritorio" in page.text_content(aviso)
    page.click("[data-vista=isai]")
    assert page.is_visible("#vista_isai")


# ------------------------------------------------------------------ Cotejos y Órdenes

def test_cotejo_y_orden_de_trabajo(pagina_con_python):
    p = pagina_con_python
    page = p.abrir()
    page.click("[data-vista=cotejo]")
    page.wait_for_selector("#vista_cotejo .ct-usuario", state="visible")

    page.click("#vista_cotejo .ct-usuario button")          # sin nombre: lo pide
    assert "nombre" in p.esperar_dialogo().lower()
    page.fill("#vista_cotejo .ct-usuario-input", "Usuario Prueba")
    page.click("#vista_cotejo .ct-usuario button")
    page.wait_for_selector("#vista_cotejo .ct-contenido", state="visible")

    page.click("text=Usar Escritorio\\Cotizaciones")
    page.wait_for_function("document.getElementById('ct_carpeta').textContent.includes('Cotizaciones')")

    page.fill("#ct_pags", "5")
    page.fill("#ct_cant", "2")
    page.click("text=➕ Agregar documento")
    page.wait_for_function("document.querySelector('#ct_previa tfoot') && "
                           "document.querySelector('#ct_previa tfoot').textContent.includes('1,204.08')")

    page.click("text=📄 Generar cotización (PDF)")
    page.wait_for_selector(".ct-resultado")
    ruta = page.text_content("#ct_resultado code").strip()
    assert Path(ruta).exists()

    # pasa a Órdenes con el PDF ya cargado
    page.click("text=📋 Pasar a Órdenes de trabajo")
    page.wait_for_selector("#vista_ordenes", state="visible")
    assert page.locator("#ot_filas tbody tr").count() == 1
    p.api.configurar_carpeta("ordenes", "escritorio")
    fila = page.locator("#ot_filas tbody tr").first
    textos = fila.locator("input[type=text]")
    textos.nth(0).fill("Compareciente Prueba")
    textos.nth(1).fill("Otorgante Prueba")
    fila.locator("input[placeholder^='Ej.']").fill("Cotejo de prueba")
    page.click("text=📋 Generar órdenes")
    page.wait_for_selector("#ot_resultado .ct-resultado")
    assert "1" in page.text_content("#ot_resultado")
    assert len(p.api._ultimas_ordenes) == 1 and Path(p.api._ultimas_ordenes[0]).exists()


# ------------------------------------------------------------------ SRE

def test_sre_llenar_y_generar(pagina_con_python, entorno):
    p = pagina_con_python
    page = p.abrir()
    page.click("[data-vista=sre]")
    page.wait_for_selector("#sre_contenido", state="visible")
    assert not page.is_visible("#sre_sin_plantilla")

    page.click("text=Usar Escritorio\\Formatos SRE")
    page.wait_for_function("document.getElementById('sre_carpeta').textContent.includes('Formatos SRE')")

    page.click("text=📄 Generar formato SRE (PDF)")      # vacío: lista lo que falta
    page.wait_for_selector("#sre_errores li")
    assert page.locator("#sre_errores li").count() >= 20

    datos = datos_sre()
    datos.pop("forma")
    page.evaluate("d => sreEscribir(d)", datos)
    page.select_option("#sre_forma_tipo", "Adjudicación")
    page.fill("#sre_forma_pct", "50")
    page.click("text=✍️ Escribir abajo")
    assert page.input_value("[data-sre=forma]") == "Adjudicación 50% (cincuenta por ciento)"

    page.click("text=📄 Generar formato SRE (PDF)")
    page.wait_for_selector("#sre_resultado .ct-resultado")
    ruta = page.text_content("#sre_resultado code").strip()
    assert Path(ruta).exists() and Path(ruta).is_relative_to(entorno.escritorio)

    # guardar predeterminados y comprobar que sobreviven a recargar la página
    page.click("text=💾 Guardar lugar, domicilio y autorizados")
    assert "guard" in p.esperar_dialogo().lower()
    page.reload()
    page.click("[data-vista=sre]")
    page.wait_for_function("document.querySelector('[data-sre=dom_calle]').value === 'Calle Ficticia'")
    assert page.input_value("[data-sre=nombre]") == ""


def test_porcentaje_en_letra(pagina):
    page = pagina.abrir()
    assert page.evaluate("[pctTexto(100), pctTexto(33.33), pctTexto(25)]") == [
        "100% (cien por ciento)", "33.33% (treinta y tres punto treinta y tres por ciento)",
        "25% (veinticinco por ciento)"]
