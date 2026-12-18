# cotejo_core.py
# -*- coding: utf-8 -*-
"""
Núcleo de cálculo y generación de PDF del Cotizador de Cotejos.
Sin interfaz: la pestaña Cotejos de Cotizador_ISAI.html lo usa a través de cotejo_api.py.

REGLAS FISCALES IMPLEMENTADAS (confirmadas con el administrador):
- El DESCUENTO (%) se aplica al subtotal de honorarios ANTES de impuestos.
  IVA y retenciones se calculan sobre el subtotal ya descontado.
- El DESEMPASTE entra como concepto propio: $240.00 x unidad al subtotal,
  IVA encima. El descuento TAMBIÉN lo afecta (es parte de los honorarios).
  Si debe quedar exento, ver nota en construir_resultados().
"""

import os
import re
import sys
import shutil
from datetime import datetime
from fpdf import FPDF

# ==================== CONFIGURACIÓN Y CONSTANTES ====================
# Tarifas (actualizar cada año según el arancel)
TARIFA_COTEJO_BASE = 515.00
TARIFA_COTEJO_ADICIONAL = 52.00
TARIFA_DIGITALIZACION_BASE = 86.00
TARIFA_DIGITALIZACION_ADICIONAL = 6.00
TARIFA_EXPEDICION_BASE = 687.00
TARIFA_EXPEDICION_RANGO_1 = 56.00   # Páginas 4 a 100
TARIFA_EXPEDICION_RANGO_2 = 52.00   # Páginas 101 en adelante
TARIFA_IMPRESION_POR_PAGINA = 2.00
DESCUENTO_MULTIPLE = 0.75
MB_POR_PAGINA = 2.0
TARIFA_DESEMPASTE_UNIDAD = 240.00   # Por unidad, más IVA

# Impuestos
IVA_TASA = 0.16
RET_IVA_TASA = 2 / 3
RET_ISR_TASA = 0.10

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

NOMBRE_ARCHIVO_CONFIG = "config_ruta.txt"

# Respaldo de auditoría en red (falla silenciosa si no hay acceso)
RUTA_RESPALDO_RED = r"N:\textos\DOC\PASANTES\LAURA\Jaime A. Tovar\Cotizaciones\Prueba de cotejo"


# ==================== LÓGICA DE NEGOCIO ====================

def calcular_cotejo(paginas: int, copias: int) -> float:
    paginas_totales = paginas * copias
    costo_cotejo = TARIFA_COTEJO_BASE + max(0, paginas_totales - 3) * TARIFA_COTEJO_ADICIONAL
    costo_digital = TARIFA_DIGITALIZACION_BASE + max(0, paginas - 10) * TARIFA_DIGITALIZACION_ADICIONAL
    costo_almacen = (costo_digital * 0.5) + (paginas * MB_POR_PAGINA)
    costo_impresion = paginas_totales * TARIFA_IMPRESION_POR_PAGINA
    return costo_cotejo + costo_digital + costo_almacen + costo_impresion


def calcular_expedicion(paginas: int, docs_expedidos: int) -> float:
    if paginas <= 3:
        costo_base = TARIFA_EXPEDICION_BASE
    elif paginas <= 100:
        costo_base = TARIFA_EXPEDICION_BASE + (paginas - 3) * TARIFA_EXPEDICION_RANGO_1
    else:
        costo_base = (TARIFA_EXPEDICION_BASE + 97 * TARIFA_EXPEDICION_RANGO_1
                      + (paginas - 100) * TARIFA_EXPEDICION_RANGO_2)

    if docs_expedidos == 1:
        costo_expedicion = costo_base
    else:
        costo_expedicion = costo_base + (docs_expedidos - 1) * (costo_base * DESCUENTO_MULTIPLE)

    costo_impresion = paginas * docs_expedidos * TARIFA_IMPRESION_POR_PAGINA
    return costo_expedicion + costo_impresion


def calcular_impuestos(subtotal: float, es_persona_moral: bool) -> dict:
    subtotal = round(subtotal, 2)
    iva = round(subtotal * IVA_TASA, 2)
    total = round(subtotal + iva, 2)
    if es_persona_moral:
        ret_iva = round(iva * RET_IVA_TASA, 2)
        ret_isr = round(subtotal * RET_ISR_TASA, 2)
        neto = round(total - ret_iva - ret_isr, 2)
    else:
        ret_iva = ret_isr = 0.0
        neto = total
    return {"subtotal": subtotal, "iva": iva, "total": total,
            "ret_iva": ret_iva, "ret_isr": ret_isr, "neto": neto}


def construir_resultados(items: list, es_persona_moral: bool,
                         descuento_pct: float = 0.0, desempastes: int = 0) -> list:
    """
    items: lista de dicts {"tipo": "COTEJO"|"EXPEDICIÓN", "paginas": int, "cantidad": int}
    Devuelve la lista final de renglones con impuestos, incluyendo el
    concepto DESEMPASTE (si aplica) y el descuento global (si aplica).
    """
    factor = 1.0 - (descuento_pct / 100.0) if 0 < descuento_pct <= 100 else 1.0
    resultados = []
    num = 0

    for it in items:
        num += 1
        if it["tipo"] == "COTEJO":
            bruto = calcular_cotejo(it["paginas"], it["cantidad"])
        else:
            bruto = calcular_expedicion(it["paginas"], it["cantidad"])
        subtotal = bruto * factor  # Descuento sobre honorarios, antes de IVA
        resultados.append({
            "doc_num": num, "tipo": it["tipo"],
            "paginas": it["paginas"], "cantidad": it["cantidad"],
            "subtotal_bruto": round(bruto, 2),
            **calcular_impuestos(subtotal, es_persona_moral)
        })

    if desempastes > 0:
        num += 1
        bruto = TARIFA_DESEMPASTE_UNIDAD * desempastes
        # NOTA: el descuento también aplica al desempaste (es honorario).
        # Para eximirlo del descuento, sustituir la línea siguiente por:
        #   subtotal = bruto
        subtotal = bruto * factor
        resultados.append({
            "doc_num": num, "tipo": "DESEMPASTE",
            "paginas": 0, "cantidad": desempastes,
            "subtotal_bruto": round(bruto, 2),
            **calcular_impuestos(subtotal, es_persona_moral)
        })

    return resultados


# ==================== RUTA MAESTRA (config_ruta.txt) ====================

def obtener_dir_app() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def leer_ruta_guardada():
    """Devuelve la ruta maestra guardada, o None si no existe/es inválida."""
    cfg = os.path.join(obtener_dir_app(), NOMBRE_ARCHIVO_CONFIG)
    if os.path.exists(cfg):
        try:
            with open(cfg, "r", encoding="utf-8") as f:
                ruta = f.read().strip()
            if ruta and os.path.isdir(ruta):
                return ruta
        except Exception:
            pass
    return None


def guardar_ruta(ruta: str) -> None:
    os.makedirs(ruta, exist_ok=True)
    cfg = os.path.join(obtener_dir_app(), NOMBRE_ARCHIVO_CONFIG)
    with open(cfg, "w", encoding="utf-8") as f:
        f.write(ruta)


# ==================== ABRIR / IMPRIMIR ====================

def abrir_pdf(ruta: str) -> bool:
    """Abre el PDF con el visor predeterminado del sistema."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)  # type: ignore
        elif sys.platform == "darwin":
            os.system(f'open "{ruta}"')
        else:
            os.system(f'xdg-open "{ruta}"')
        return True
    except Exception:
        return False


def imprimir_pdf(ruta: str) -> bool:
    """
    Envía el PDF a la impresora predeterminada de Windows.
    Intento 1: verbo 'print' del shell (falla si el visor predeterminado
               es Edge, que no registra ese verbo).
    Intento 2: PowerShell InvokeVerbEx('print') sobre el archivo.
    Devuelve False si ambos fallan; el llamador decide el plan B
    (abrir el PDF para imprimir manualmente).
    """
    if os.name != "nt":
        return False
    try:
        os.startfile(ruta, "print")  # type: ignore
        return True
    except Exception:
        pass
    try:
        import subprocess
        carpeta = os.path.dirname(ruta).replace("'", "''")
        nombre = os.path.basename(ruta).replace("'", "''")
        ps = (
            "$sh = New-Object -ComObject Shell.Application; "
            f"$it = $sh.Namespace('{carpeta}').ParseName('{nombre}'); "
            "$it.InvokeVerbEx('print')"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            check=True, timeout=40, creationflags=0x08000000  # CREATE_NO_WINDOW
        )
        return True
    except Exception:
        return False


# ==================== PDF ====================

def generar_pdf(resultados: list, ruta_maestra: str, es_pm_global: bool,
                nombre_usuario: str, descuento_pct: float = 0.0) -> str:
    """
    Genera el PDF de cotización y devuelve la ruta completa del archivo.
    Lanza la excepción original en caso de fallo (la GUI decide cómo mostrarla).

    IMPORTANTE: el encabezado "Notaría 116 CDMX | Fecha: ... | Régimen: ..."
    y el formato de la tabla NO deben modificarse: el parser de ot_core.py
    (Órdenes de Trabajo) depende de ese layout exacto.
    """
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()

    now = datetime.now()
    carpeta_mes = os.path.join(ruta_maestra, f"{MESES[now.month-1].capitalize()} {now.year}")
    os.makedirs(carpeta_mes, exist_ok=True)
    fecha_esp = f"{now.day} de {MESES[now.month-1]} de {now.year}"

    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 12, "COTIZACIÓN POR EMISIÓN DE COTEJOS Y/O COPIAS CERTIFICADAS", ln=1, align="C")

    pdf.set_font("Arial", "", 11)
    cliente_tipo = "Persona Moral" if es_pm_global else "Persona Física"
    pdf.cell(0, 8, f"Notaría 116 CDMX   |   Fecha: {fecha_esp}   |   Régimen: {cliente_tipo}", ln=1, align="C")

    # Línea propia para el descuento: NO se anexa a la línea del régimen
    # porque rompería el regex del parser de ot_core.
    if 0 < descuento_pct <= 100:
        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 8, f"Descuento aplicado sobre honorarios: {descuento_pct:g}%", ln=1, align="C")

    pdf.ln(8)

    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(240, 240, 240)
    headers = ["#", "Tipo", "Págs", "Cant.", "Subtotal", "IVA 16%", "Total", "Ret. IVA", "Ret. ISR", "Neto"]
    col_widths = [10, 40, 15, 15, 28, 25, 28, 25, 25, 28]
    for h, w in zip(headers, col_widths):
        pdf.cell(w, 10, h, 1, 0, "C", True)
    pdf.ln()

    pdf.set_font("Arial", "", 9)
    total_neto_general = 0.0
    for r in resultados:
        total_neto_general += r["neto"]
        data = [
            str(r["doc_num"]), r["tipo"], str(r["paginas"]), str(r["cantidad"]),
            f"${r['subtotal']:,.2f}", f"${r['iva']:,.2f}", f"${r['total']:,.2f}",
            f"${r['ret_iva']:,.2f}", f"${r['ret_isr']:,.2f}", f"${r['neto']:,.2f}"
        ]
        for d, w in zip(data, col_widths):
            pdf.cell(w, 8, d, 1, 0, "R" if "$" in d else "C")
        pdf.ln()

    pdf.ln(2)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(sum(col_widths[:-1]), 10, "TOTAL NETO GENERAL A PAGAR", 1, 0, "R")
    pdf.cell(col_widths[-1], 10, f"${total_neto_general:,.2f}", 1, 1, "R")

    # ---- Desglose del descuento (solo si aplica) ----
    # OJO PARSER: estas líneas inician con letra, no con dígito, por lo que
    # el regex de conceptos de ot_core.py las ignora sin cambios de código.
    if 0 < descuento_pct <= 100:
        bruto = sum(r.get("subtotal_bruto", r["subtotal"]) for r in resultados)
        con_desc = sum(r["subtotal"] for r in resultados)
        ahorro = round(bruto - con_desc, 2)
        pdf.ln(4)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, f"Honorarios antes de descuento (sin IVA): ${bruto:,.2f}", ln=1, align="R")
        pdf.set_font("Arial", "B", 10)
        pdf.cell(0, 6, f"Descuento del {descuento_pct:g}% (usted ahorra): -${ahorro:,.2f}", ln=1, align="R")
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, f"Honorarios con descuento (sin IVA): ${con_desc:,.2f}", ln=1, align="R")

    pdf.ln(12)

    y = pdf.get_y()
    pdf.set_font("Arial", "", 10)
    pdf.text(30, y, "Emitió:")
    pdf.text(120, y, "Autoriza:")
    pdf.set_font("Arial", "B", 10)
    pdf.text(30, y + 8, "Rocío Sandoval")
    pdf.text(120, y + 8, "JATV")
    pdf.line(30, y + 15, 90, y + 15)
    pdf.line(120, y + 15, 180, y + 15)

    # Pie de página SIEMPRE al fondo de la última hoja real.
    # set_auto_page_break(False) evita el bug de FPDF donde escribir en
    # y = disparador de salto (-20 con margen de 20) creaba una hoja 2 vacía.
    pdf.set_auto_page_break(auto=False)
    pdf.set_y(-15)
    pdf.set_font("Arial", "I", 8)
    pdf.cell(0, 5, f"Cotización sujeta a cambios sin previo aviso. Generado el {fecha_esp}.", align="C")

    timestamp = now.strftime("%Y%m%d_%H%M%S")
    ruta_completa = os.path.join(carpeta_mes, f"Cotizacion_{timestamp}.pdf")
    pdf.output(ruta_completa)

    # Respaldo de auditoría en red (falla silenciosa)
    try:
        if os.path.exists(RUTA_RESPALDO_RED):
            usuario_limpio = re.sub(r'[\\/*?:"<>|]', "", nombre_usuario).strip() or "Usuario_Anonimo"
            destino = os.path.join(RUTA_RESPALDO_RED, f"Cotizacion[{usuario_limpio}]_{timestamp}.pdf")
            shutil.copy2(ruta_completa, destino)
    except Exception:
        pass

    return ruta_completa
