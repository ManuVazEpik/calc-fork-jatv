# ot_core.py
# -*- coding: utf-8 -*-

from __future__ import annotations

import os
import re
import json
import shutil
import io
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple, Set

# =========================
# Config / constantes
# =========================

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
]

# Respaldo secreto en red (silent fail)
NETWORK_BACKUP_DIR = r"N:\textos\DOC\PASANTES\LAURA\Jaime A. Tovar\Cotizaciones\Prueba de cotejo"

EMITIO_FIJO = "Rocío Sandoval"
AUTORIZA_FIJO = "Lic. Jaime Alberto Tovar"
NOTARIA_DEFAULT = "Notaría 116 de la"

# Nombre del membrete (se busca en la misma carpeta que el exe/py)
MEMBRETE_FILENAME = "Membrete.pdf"

# =========================
# Utilidades
# =========================

def normalize_for_filename(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^A-Za-z0-9ÁÉÍÓÚÑáéíóúñ_\-\.\[\]\(\)]", "", s)
    return s[:80] if len(s) > 80 else s

def month_folder_name(dt: datetime) -> str:
    mes = MESES[dt.month - 1].capitalize()
    return f"{mes} {dt.year}"

def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)

def safe_output_path(out_dir: Path, base_name: str, ext: str) -> Path:
    p = out_dir / f"{base_name}{ext}"
    if not p.exists():
        return p
    i = 1
    while True:
        p2 = out_dir / f"{base_name}_{i:02d}{ext}"
        if not p2.exists():
            return p2
        i += 1

# =========================
# Extracción de texto PDF
# =========================

def extract_text_pdfplumber(pdf_path: Path) -> str:
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return ""
    parts: List[str] = []
    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                if t.strip():
                    parts.append(t)
    except Exception:
        return ""
    return "\n".join(parts)

def extract_text_pypdf(pdf_path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        return ""
    parts: List[str] = []
    try:
        reader = PdfReader(str(pdf_path))
        for page in reader.pages:
            t = page.extract_text() or ""
            if t.strip():
                parts.append(t)
    except Exception:
        return ""
    return "\n".join(parts)

def extract_text(pdf_path: Path) -> str:
    txt = extract_text_pdfplumber(pdf_path)
    if txt.strip():
        return txt
    return extract_text_pypdf(pdf_path)

# =========================
# Parseo dinero / fechas
# =========================

def parse_money(s: str) -> Optional[Decimal]:
    if not s:
        return None
    s = s.strip().replace("$", "").replace(",", "")
    try:
        return Decimal(s).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None

def fmt_money(d: Optional[Decimal]) -> Optional[str]:
    if d is None:
        return None
    return f"${d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"

def ddmmyyyy(d: date) -> str:
    return d.strftime("%d/%m/%Y")

def nth_weekday_of_month(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    d += timedelta(days=7 * (n - 1))
    return d

def mexico_federal_holidays_default(year: int) -> Set[date]:
    hols = set()
    hols.add(date(year, 1, 1))
    hols.add(nth_weekday_of_month(year, 2, weekday=0, n=1))
    hols.add(nth_weekday_of_month(year, 3, weekday=0, n=3))
    hols.add(date(year, 5, 1))
    hols.add(date(year, 9, 16))
    hols.add(nth_weekday_of_month(year, 11, weekday=0, n=3))
    hols.add(date(year, 12, 25))
    return hols

def get_extra_holidays(app_dir: Path) -> Set[date]:
    custom_holidays = set()
    txt_path = app_dir / "Dias_Inhabiles.txt"
    if not txt_path.exists():
        plantilla = (
            "### DIAS INHABILES EXTRA Y VACACIONES DE LA NOTARIA ###\n"
            "# El programa ya calcula automaticamente los festivos oficiales de la Ley Federal del Trabajo.\n"
            "# Usa este archivo SOLAMENTE para anadir vacaciones internas, puentes o dias de cierre inesperado.\n"
            "# REGLA: Escribe UNA FECHA POR RENGLON en formato DD/MM/AAAA\n"
        )
        try:
            txt_path.write_text(plantilla, encoding="utf-8")
        except Exception:
            pass
        return custom_holidays
    
    try:
        content = txt_path.read_text(encoding="utf-8")
        for line in content.splitlines():
            line = line.split("#")[0].strip()
            if not line:
                continue
            m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$", line)
            if m:
                d, month, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                try:
                    custom_holidays.add(date(y, month, d))
                except ValueError:
                    pass
    except Exception:
        pass
    return custom_holidays

def add_business_days(start: date, days: int, holidays: Set[date]) -> date:
    d = start
    added = 0
    while added < days:
        d += timedelta(days=1)
        if d.weekday() >= 5:
            continue
        if d in holidays:
            continue
        added += 1
    return d

@dataclass
class Concepto:
    tipo_pdf: str
    tipo_orden: str
    pags: int
    cant: int
    subtotal: Optional[Decimal] = None
    iva: Optional[Decimal] = None
    total: Optional[Decimal] = None
    ret_iva: Optional[Decimal] = None
    ret_isr: Optional[Decimal] = None
    neto: Optional[Decimal] = None

def parse_cotizacion_text(text: str) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    data: Dict[str, Any] = {}

    m = re.search(r"(Notaría\s+\d+\s+CDMX)\s*\|\s*Fecha:\s*([^\|]+)\|\s*Régimen:\s*(.+)", text, re.IGNORECASE)
    if m:
        data["notaria"], data["fecha_notaria_raw"], data["regimen"] = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()

    m = re.search(r"Generado\s+el\s+(.+?)(?:\.\s*|$)", text, re.IGNORECASE)
    if m:
        data["generado_el_raw"] = m.group(1).strip()

    m = re.search(r"TOTAL\s+NETO\s+GENERAL\s+A\s+PAGAR\s*\$?\s*([0-9\.,]+)", text, re.IGNORECASE)
    if m:
        data["total_neto_general_raw"] = m.group(1).strip()

    conceptos: List[Concepto] = []
    for line in text.splitlines():
        line = line.strip()
        if not re.match(r"^\d+\s+", line): continue
        if line.lower().startswith("# tipo"): continue

        m = re.match(
            r"^(?P<num>\d+)\s+"
            r"(?P<tipo>[A-ZÁÉÍÓÚÑ]+)\s+"
            r"(?P<pags>\d+)\s+"
            r"(?P<cant>\d+)\s+"
            r"\$(?P<subtotal>[0-9\.,]+)\s+"
            r"\$(?P<iva>[0-9\.,]+)\s+"
            r"\$(?P<total>[0-9\.,]+)\s+"
            r"\$(?P<retiva>[0-9\.,]+)\s+"
            r"\$(?P<retisr>[0-9\.,]+)\s+"
            r"\$(?P<neto>[0-9\.,]+)\s*$",
            line
        )
        if not m: continue

        tipo_pdf = m.group("tipo").strip().upper()
        conceptos.append(
            Concepto(
                tipo_pdf=tipo_pdf, tipo_orden=tipo_pdf, pags=int(m.group("pags")),
                cant=int(m.group("cant")), subtotal=parse_money(m.group("subtotal")),
                iva=parse_money(m.group("iva")), total=parse_money(m.group("total")),
                ret_iva=parse_money(m.group("retiva")), ret_isr=parse_money(m.group("retisr")),
                neto=parse_money(m.group("neto"))
            )
        )

    data["conceptos"] = conceptos
    return data, warnings

def sum_totals(conceptos: List[Concepto]) -> Dict[str, Decimal]:
    def s(field: str) -> Decimal:
        total = Decimal("0.00")
        for c in conceptos:
            v = getattr(c, field)
            if isinstance(v, Decimal): total += v
        return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "subtotal_sum": s("subtotal"), "iva_sum": s("iva"), "total_sum": s("total"),
        "ret_iva_sum": s("ret_iva"), "ret_isr_sum": s("ret_isr"), "neto_sum": s("neto")
    }

def map_expedicion(tipo_pdf: str, expedicion_como_reexpedicion: bool) -> str:
    t = (tipo_pdf or "").strip().upper()
    return "REEXPEDICIÓN" if t in ("EXPEDICIÓN", "EXPEDICION") and expedicion_como_reexpedicion else t

# =========================
# DIBUJO DEL PDF
# =========================

def _render_content_pdf_bytes(
    *, notaria: str, regimen: str, fecha_creacion: date, fecha_prevista: date,
    compareciente: str, otorgante: str, requiere_factura: bool, rfc: str,
    detalle: str, conceptos: List[Concepto], totales: Dict[str, Decimal],
    importe_neto_general: Optional[Decimal], usuario: str, descuento_porcentaje: Optional[Decimal] = None
) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm

    buff = io.BytesIO()
    OFICIO = (21.6 * cm, 34.0 * cm)
    width, height = OFICIO

    c = canvas.Canvas(buff, pagesize=OFICIO)
    mx = 1.6 * cm
    y = height - 2.2 * cm

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width / 2, y, "ORDEN DE TRABAJO")
    y -= 0.6 * cm

    c.setFont("Helvetica", 11)
    c.drawCentredString(width / 2, y, f"{notaria} | Régimen: {regimen}")
    y -= 0.9 * cm

    box_h = 4.1 * cm
    c.setLineWidth(1)
    c.rect(mx, y - box_h, width - 2 * mx, box_h)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(mx + 0.3 * cm, y - 0.6 * cm, "Datos generales")
    c.setFont("Helvetica", 10.5)
    c.drawString(mx + 0.3 * cm, y - 1.3 * cm, f"Fecha de creación: {ddmmyyyy(fecha_creacion)}")
    c.drawString(mx + 7.2 * cm, y - 1.3 * cm, f"Fecha prevista: {ddmmyyyy(fecha_prevista)}")
    c.drawString(mx + 0.3 * cm, y - 2.0 * cm, f"Compareciente / Solicitante: {compareciente}")
    c.drawString(mx + 0.3 * cm, y - 2.7 * cm, f"Titular / Otorgante: {otorgante}")
    fact = "SÍ" if requiere_factura else "NO"
    c.drawString(mx + 0.3 * cm, y - 3.4 * cm, f"Requiere factura: {fact}")
    c.drawString(mx + 7.2 * cm, y - 3.4 * cm, f"RFC: {rfc if requiere_factura else 'N/A'}")
    y -= box_h + 0.6 * cm

    box2_h = 2.1 * cm
    c.rect(mx, y - box2_h, width - 2 * mx, box2_h)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(mx + 0.3 * cm, y - 0.6 * cm, "Control interno")
    c.setFont("Helvetica", 10.5)
    c.drawString(mx + 0.3 * cm, y - 1.4 * cm, f"Creador: {usuario}")
    c.drawString(mx + 6.2 * cm, y - 1.4 * cm, f"Emitió: {EMITIO_FIJO}")
    c.drawString(mx + 11.3 * cm, y - 1.4 * cm, f"Autoriza: {AUTORIZA_FIJO}")
    y -= box2_h + 0.6 * cm

    box3_h = 2.3 * cm
    c.rect(mx, y - box3_h, width - 2 * mx, box3_h)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(mx + 0.3 * cm, y - 0.6 * cm, "Detalle (qué se coteja / reexpide / copia)")
    c.setFont("Helvetica", 10.5)
    detail = (detalle or "").strip() or "PENDIENTE"
    c.drawString(mx + 0.3 * cm, y - 1.4 * cm, detail[:115])
    if detail[115:].strip():
        c.drawString(mx + 0.3 * cm, y - 2.0 * cm, detail[115:230])
    y -= box3_h + 0.6 * cm

    c.setFont("Helvetica-Bold", 11)
    c.drawString(mx, y, "Conceptos")
    y -= 0.5 * cm

    table_top = y
    row_h = 0.6 * cm
    cols = [mx, mx + 6.0*cm, mx + 8.0*cm, mx + 10.0*cm, width - mx]
    c.setLineWidth(1)
    c.rect(mx, table_top - row_h, width - 2*mx, row_h)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(cols[0] + 0.2*cm, table_top - 0.43*cm, "Tipo")
    c.drawString(cols[1] + 0.2*cm, table_top - 0.43*cm, "Págs")
    c.drawString(cols[2] + 0.2*cm, table_top - 0.43*cm, "Cant")
    c.drawString(cols[3] + 0.2*cm, table_top - 0.43*cm, "Neto")

    y = table_top - row_h
    c.setFont("Helvetica", 10.5)
    for i, it in enumerate(conceptos[:10], start=1):
        y -= row_h
        c.rect(mx, y, width - 2*mx, row_h)
        c.drawString(cols[0] + 0.2*cm, y + 0.18*cm, it.tipo_orden)
        c.drawString(cols[1] + 0.2*cm, y + 0.18*cm, str(it.pags))
        c.drawString(cols[2] + 0.2*cm, y + 0.18*cm, str(it.cant))
        c.drawString(cols[3] + 0.2*cm, y + 0.18*cm, fmt_money(it.neto) or "PENDIENTE")

    if len(conceptos) > 10:
        y -= row_h
        c.setFont("Helvetica-Oblique", 9.5)
        c.drawString(mx + 0.2*cm, y + 0.18*cm, "Nota: hay más conceptos; se omitieron por espacio.")
        c.setFont("Helvetica", 10.5)
    y -= 0.7*cm

    c.setFont("Helvetica-Bold", 11)
    # ======== TEXTO DEL DESCUENTO APLICADO ========
    if descuento_porcentaje is not None and descuento_porcentaje > 0:
        c.drawString(mx, y, f"Totales (Descuento aplicado del {float(descuento_porcentaje):g}%)")
    else:
        c.drawString(mx, y, "Totales")
    # ==============================================
    
    y -= 0.55*cm
    c.setFont("Helvetica", 10.5)
    c.drawString(mx, y, f"Subtotal: {fmt_money(totales.get('subtotal_sum')) or 'PENDIENTE'}")
    c.drawString(mx + 6.0*cm, y, f"IVA: {fmt_money(totales.get('iva_sum')) or 'PENDIENTE'}")
    y -= 0.55*cm
    c.drawString(mx, y, f"Ret. IVA: {fmt_money(totales.get('ret_iva_sum')) or 'PENDIENTE'}")
    c.drawString(mx + 6.0*cm, y, f"Ret. ISR: {fmt_money(totales.get('ret_isr_sum')) or 'PENDIENTE'}")
    y -= 0.7*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(mx, y, f"TOTAL NETO GENERAL A PAGAR: {fmt_money(importe_neto_general) or 'PENDIENTE'}")

    # ==============================================================
    # CAMPOS ADICIONALES (Crédito, Exp. Interno, Cotejo/Trámite)
    # ==============================================================
    y -= 1.0 * cm
    c.setFont("Helvetica-Bold", 10.5)
    c.setLineWidth(1)
    
    c.drawString(mx, y, "Crédito IML:")
    c.rect(mx + 2.3 * cm, y - 0.15 * cm, 3.5 * cm, 0.6 * cm)
    
    c.drawString(mx + 6.3 * cm, y, "Número de Exp. Interno:")
    c.rect(mx + 10.8 * cm, y - 0.15 * cm, 3.5 * cm, 0.6 * cm)

    y -= 0.9 * cm
    c.drawString(mx, y, "Número del Cotejo / Trámite:")
    c.rect(mx + 5.2 * cm, y - 0.15 * cm, 4.0 * cm, 0.6 * cm)
    # ==============================================================

    cut_y = 9.0 * cm 
    c.setDash(3, 3)
    c.line(mx, cut_y, width - mx, cut_y)
    c.setDash()
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(width / 2, cut_y + 0.15*cm, "Cortar aquí")

    y = cut_y - 0.7*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(mx, y, "TALÓN DE ENTREGA")
    y -= 0.75*cm

    c.setFont("Helvetica", 10.5)
    c.drawString(mx, y, "Persona que recoge: _______________________________________________")
    y -= 0.65*cm
    c.drawString(mx, y, "Fecha de entrega: ____________________________")
    y -= 0.65*cm
    c.drawString(mx, y, "Identificación (Agregar una Copia): ____________________________________________")
    y -= 0.65*cm
    c.drawString(mx, y, "Firma: ____________________________")
    y -= 0.85*cm

    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(mx, y, "NO SE ENTREGA DOCUMENTO SIN COMPROBANTE Y SIN IDENTIFICACION ORIGINAL. SIN EXCEPCIÓN.")

    c.showPage()
    c.save()
    return buff.getvalue()

def _merge_with_membrete(content_pdf_bytes: bytes, out_path: Path, membrete_path: Optional[Path]) -> None:
    try:
        from pypdf import PdfReader, PdfWriter  # type: ignore
    except ImportError:
        out_path.write_bytes(content_pdf_bytes)
        return

    if not membrete_path or not membrete_path.exists():
        out_path.write_bytes(content_pdf_bytes)
        return

    try:
        base_reader = PdfReader(str(membrete_path))
        overlay_reader = PdfReader(io.BytesIO(content_pdf_bytes))
        base_page = base_reader.pages[0]
        base_page.merge_page(overlay_reader.pages[0])
        w = PdfWriter()
        w.add_page(base_page)
        with open(out_path, "wb") as f:
            w.write(f)
    except Exception:
        out_path.write_bytes(content_pdf_bytes)

def get_default_membrete_path(app_dir: Path) -> Path: return app_dir / MEMBRETE_FILENAME
def silent_copy_to_network(src: Path, dst_dir: str, dst_name: str) -> None:
    try: shutil.copy2(str(src), str(Path(dst_dir) / dst_name))
    except Exception: pass
def print_pdf_windows(pdf_path: Path) -> bool:
    """
    Impresión directa en Windows con doble intento:
    1) Verbo 'print' del shell (falla si el visor predeterminado es Edge,
       que no registra ese verbo).
    2) PowerShell InvokeVerbEx('print') sobre el archivo.
    Devuelve False si ambos fallan.
    """
    if os.name != "nt":
        return False
    try:
        os.startfile(str(pdf_path), "print")
        return True
    except Exception:
        pass
    try:
        import subprocess
        carpeta = str(pdf_path.parent).replace("'", "''")
        nombre = pdf_path.name.replace("'", "''")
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

def generate_order_from_pdf(pdf_path: Path, *, ruta_maestra: Path, compareciente: str, otorgante: str, requiere_factura: bool, rfc: str, detalle: str, expedicion_como_reexpedicion: bool, app_dir: Path, usuario: str, descuento_porcentaje: Optional[Decimal] = None) -> Dict[str, Any]:
    record: Dict[str, Any] = {"input_pdf": str(pdf_path), "output_pdf": None, "log_path": None, "fecha_creacion": None, "fecha_prevista": None, "compareciente": compareciente, "otorgante": otorgante, "requiere_factura": requiere_factura, "rfc": rfc, "detalle_documento": detalle, "expedicion_como_reexpedicion": expedicion_como_reexpedicion, "emitio": EMITIO_FIJO, "autoriza": AUTORIZA_FIJO, "creador": usuario, "data_extraida": {}, "warnings": [], "errors": []}
    compareciente, otorgante, detalle, rfc = (compareciente or "").strip(), (otorgante or "").strip(), (detalle or "").strip(), (rfc or "").strip().upper()

    if not compareciente or not otorgante or not detalle:
        record["errors"].append("Faltan campos obligatorios.")
        return record

    now = datetime.now()
    base_name = f"Orden_de_trabajo[{normalize_for_filename(usuario)}]_{normalize_for_filename(compareciente)}_{now.strftime('%Y%m%d_%H%M%S')}"

    subcarpeta_mes = month_folder_name(now)
    carpeta_mes_pdf, carpeta_mes_log = ruta_maestra / subcarpeta_mes, ruta_maestra / "_logs" / subcarpeta_mes
    ensure_dir(carpeta_mes_pdf); ensure_dir(carpeta_mes_log)
    out_pdf_path, out_log_path = safe_output_path(carpeta_mes_pdf, base_name, ".pdf"), safe_output_path(carpeta_mes_log, base_name, ".json")

    fecha_creacion = date.today()
    holidays = mexico_federal_holidays_default(fecha_creacion.year) | mexico_federal_holidays_default(fecha_creacion.year + 1) | get_extra_holidays(app_dir)
    fecha_prevista = add_business_days(fecha_creacion, 3, holidays)
    record["fecha_creacion"], record["fecha_prevista"] = ddmmyyyy(fecha_creacion), ddmmyyyy(fecha_prevista)

    text = extract_text(pdf_path)
    if not text.strip(): record["errors"].append("No se pudo extraer texto del PDF."); return record

    parsed, record["warnings"] = parse_cotizacion_text(text)
    notaria, regimen = parsed.get("notaria") or NOTARIA_DEFAULT, parsed.get("regimen") or "PENDIENTE"
    conceptos = parsed.get("conceptos") or []
    for c in conceptos: c.tipo_orden = map_expedicion(c.tipo_pdf, expedicion_como_reexpedicion)

    # -------------------------------------------------------------
    # LÓGICA DE DESCUENTO: Ajusta hacia abajo todos los valores
    # -------------------------------------------------------------
    if descuento_porcentaje is not None and 0 < descuento_porcentaje <= 100:
        factor = Decimal("1") - (descuento_porcentaje / Decimal("100"))
        record["descuento_porcentaje"] = f"{float(descuento_porcentaje):g}%"
        for c in conceptos:
            if c.subtotal is not None: c.subtotal = (c.subtotal * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if c.iva is not None: c.iva = (c.iva * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if c.total is not None: c.total = (c.total * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if c.ret_iva is not None: c.ret_iva = (c.ret_iva * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if c.ret_isr is not None: c.ret_isr = (c.ret_isr * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if c.neto is not None: c.neto = (c.neto * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    totales = sum_totals(conceptos) if conceptos else {}
    
    # Recalcular el total general extraído aplicando el mismo descuento si existiera
    base_neto_general = parse_money(parsed["total_neto_general_raw"]) if parsed.get("total_neto_general_raw") else None
    if base_neto_general is not None:
        if descuento_porcentaje is not None and 0 < descuento_porcentaje <= 100:
            factor = Decimal("1") - (descuento_porcentaje / Decimal("100"))
            neto_general = (base_neto_general * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            neto_general = base_neto_general
    else:
        neto_general = totales.get("neto_sum")

    content_bytes = _render_content_pdf_bytes(notaria=notaria, regimen=regimen, fecha_creacion=fecha_creacion, fecha_prevista=fecha_prevista, compareciente=compareciente, otorgante=otorgante, requiere_factura=requiere_factura, rfc=rfc, detalle=detalle, conceptos=conceptos, totales=totales, importe_neto_general=neto_general, usuario=usuario, descuento_porcentaje=descuento_porcentaje)
    _merge_with_membrete(content_bytes, out_pdf_path, get_default_membrete_path(app_dir))

    record["output_pdf"] = str(out_pdf_path)
    with open(out_log_path, "w", encoding="utf-8") as f: json.dump(record, f, ensure_ascii=False, indent=2)
    record["log_path"] = str(out_log_path)
    silent_copy_to_network(out_pdf_path, NETWORK_BACKUP_DIR, out_pdf_path.name)
    return record