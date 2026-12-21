# sre_core.py
# -*- coding: utf-8 -*-
"""
Llenado del formato SRE-2022-084-006-A (Convenio de renuncia, art. 10 A de la
Ley de Inversión Extranjera, personas físicas).

La plantilla en blanco (sre/SRE-2022-084-006-A_plantilla.pdf) no tiene campos
rellenables: este módulo escribe cada dato en la posición de su recuadro con
reportlab y lo funde con la plantilla usando pypdf.

Coordenadas: en puntos, medidas desde la ESQUINA SUPERIOR de la página (como las
da pdfplumber). Página de la plantilla: 609.48 x 780 pt. Si la SRE publica un
formato nuevo con otra distribución, solo hay que ajustar CAMPOS / CAJAS.
"""

from __future__ import annotations

import io
import os
import sys
from datetime import date
from typing import Dict, List, Tuple

from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PLANTILLA = "SRE-2022-084-006-A_plantilla.pdf"
FUENTE = "Helvetica"          # métricas de Arial; viene incluida en todo lector de PDF
TAM_LINEA = 11                 # tamaño normal de los datos de una línea
TAM_MIN = 6                    # nunca se escribe más chico que esto

# ----------------------------------------------------------------------------
# Campos de una línea: clave -> (página 0-based, x0, x1, top, bottom, alineación)
# ----------------------------------------------------------------------------
CAMPOS: Dict[str, Tuple[int, float, float, float, float, str]] = {
    # Página 1 — encabezado
    "lugar":              (0, 46, 288, 257.5, 281.5, "centro"),
    "fecha_dd":           (0, 307, 404, 257.5, 268.5, "centro"),
    "fecha_mm":           (0, 407, 489, 257.5, 268.5, "centro"),
    "fecha_aaaa":         (0, 492, 563, 257.5, 268.5, "centro"),
    "dof_dd":             (0, 307, 397, 214.0, 233.0, "centro"),
    "dof_mm":             (0, 401, 474, 214.0, 233.0, "centro"),
    "dof_aaaa":           (0, 478, 563, 214.0, 233.0, "centro"),
    # I. Datos generales
    "nombre":             (0, 84, 303, 396.5, 416.5, "izq"),
    "nacionalidad":       (0, 366, 563, 396.5, 416.5, "izq"),
    "calidad_migratoria": (0, 123, 303, 416.9, 435.8, "izq"),
    "documento":          (0, 448, 563, 416.9, 435.8, "izq"),
    # II. Domicilio para oír y recibir notificaciones
    "dom_calle":          (0, 71, 303, 465.3, 484.3, "izq"),
    "dom_cp":             (0, 368, 563, 465.3, 484.3, "izq"),
    "dom_num_ext":        (0, 115, 303, 484.8, 503.6, "izq"),
    "dom_estado":         (0, 342, 563, 484.8, 503.6, "izq"),
    "dom_num_int":        (0, 114, 303, 504.1, 523.1, "izq"),
    "dom_localidad":      (0, 391, 563, 504.1, 523.1, "izq"),
    "dom_colonia":        (0, 81, 303, 523.5, 542.4, "izq"),
    "dom_calle_posterior": (0, 410, 563, 523.5, 542.4, "izq"),
    "dom_municipio":      (0, 127, 303, 542.9, 561.8, "izq"),
    "dom_entre_calles":   (0, 414, 563, 542.9, 561.8, "izq"),
    # Página 2 — III. Descripción y ubicación del inmueble
    "inm_calle":          (1, 73, 295, 154.2, 183.9, "izq"),
    "inm_num_ext":        (1, 371, 428, 154.2, 183.9, "izq"),
    "inm_num_int":        (1, 434, 566, 170.0, 183.9, "izq"),
    "inm_colonia":        (1, 48, 295, 198.0, 214.0, "izq"),
    "inm_municipio":      (1, 383, 566, 184.3, 214.0, "izq"),
    "inm_estado":         (1, 80, 295, 214.5, 244.1, "izq"),
    "inm_cp":             (1, 360, 566, 214.5, 244.1, "izq"),
    "inm_superficie":     (1, 235, 566, 244.6, 274.2, "izq"),
    # Página 4 — Anexo
    "anx_superficie":     (3, 204, 567, 228.3, 249.9, "izq"),
    "anx_medidas":        (3, 204, 567, 249.9, 271.6, "izq"),
}

# ----------------------------------------------------------------------------
# Cajas de varias líneas: clave -> lista de (página, x0, x1, top, bottom)
# Si el texto no cabe en la primera caja, sigue en la siguiente.
# ----------------------------------------------------------------------------
CAJAS: Dict[str, List[Tuple[int, float, float, float, float]]] = {
    "autorizados":   [(0, 47, 566, 609.5, 648.0)],
    "descripcion":   [(1, 48, 565, 296.0, 455.0)],
    "forma":         [(1, 48, 565, 505.0, 531.0)],
    # Sección V: empieza en la página 2 y continúa en el recuadro grande de la página 3
    "medidas":       [(1, 48, 565, 586.0, 685.0), (2, 48, 565, 113.0, 486.0)],
    "anx_colindancias": [(3, 205, 566, 281.0, 567.0)],
}
TAM_CAJA = {"autorizados": 7, "descripcion": 11, "forma": 12, "medidas": 11, "anx_colindancias": 9}
CENTRADO = {"forma"}
INTERLINEA = {"autorizados": 1.05}          # el resto usa 1.18 veces el tamaño de letra
MINIMO = {"autorizados": 4.5}               # la lista de autorizados es larga: se permite letra menor
SIN_MAYUSCULAS = {"autorizados"}            # los nombres se dejan como se escriben

# Campos que el instructivo pide (los "(opcional)" del formato no están aquí)
OBLIGATORIOS = {
    "fecha": "Fecha de solicitud",
    "nombre": "Nombre", "nacionalidad": "Nacionalidad",
    "calidad_migratoria": "Calidad migratoria", "documento": "Número de documento migratorio",
    "dom_calle": "Domicilio: calle", "dom_num_ext": "Domicilio: número exterior",
    "dom_colonia": "Domicilio: colonia", "dom_municipio": "Domicilio: municipio o alcaldía",
    "dom_cp": "Domicilio: código postal", "dom_estado": "Domicilio: estado",
    "inm_calle": "Inmueble: calle", "inm_num_ext": "Inmueble: número exterior",
    "inm_colonia": "Inmueble: colonia", "inm_municipio": "Inmueble: municipio o alcaldía",
    "inm_estado": "Inmueble: estado", "inm_cp": "Inmueble: código postal",
    "inm_superficie": "Superficie del inmueble", "descripcion": "Descripción del inmueble",
    "forma": "Forma de adquisición y porcentaje", "medidas": "Medidas, linderos y colindancias",
}

NOMBRES_CAMPO = {**OBLIGATORIOS, "lugar": "Lugar de solicitud", "autorizados": "Personas autorizadas",
                 "dom_num_int": "Domicilio: número interior", "dom_localidad": "Localidad",
                 "dom_calle_posterior": "Calle posterior", "dom_entre_calles": "Entre qué calles",
                 "inm_num_int": "Inmueble: número interior", "anx_superficie": "Anexo: superficie total",
                 "anx_medidas": "Anexo: medidas del inmueble", "anx_colindancias": "Anexo: colindancias",
                 "dof": "Fecha de publicación en el DOF"}


# ============================================================================ utilidades

def ruta_plantilla() -> str:
    """Dentro del .exe la plantilla va en _MEIPASS/sre; en desarrollo, en <repo>/sre."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "sre", PLANTILLA)  # type: ignore[attr-defined]
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sre", PLANTILLA)


def _limpio(v) -> str:
    return " ".join(str(v or "").replace("\r", "").split()) if v is not None else ""


def _limpio_multilinea(v) -> str:
    lineas = [" ".join(l.split()) for l in str(v or "").replace("\r", "").split("\n")]
    while lineas and not lineas[-1]:
        lineas.pop()
    while lineas and not lineas[0]:
        lineas.pop(0)
    return "\n".join(lineas)


def _envolver(texto: str, ancho: float, tam: float) -> List[str]:
    """Parte el texto en renglones que caben en 'ancho'; respeta los saltos de línea del usuario."""
    renglones: List[str] = []
    for parrafo in texto.split("\n"):
        renglones.extend(simpleSplit(parrafo, FUENTE, tam, ancho) or [""])
    return renglones


def _acomodar_caja(texto: str, cajas, tam_max: float, tam_min: float = TAM_MIN, interlinea: float = 1.18):
    """
    Busca el tamaño de letra más grande (de tam_max a TAM_MIN) con el que el texto cabe
    en las cajas, llenando una y siguiendo en la siguiente.
    Devuelve (tam, [(caja, [renglones]), ...]) o None si no cabe ni al mínimo.
    """
    tam = tam_max
    while tam >= tam_min - 1e-6:
        reparto, resto = [], texto
        for caja in cajas:
            if not resto:
                reparto.append((caja, []))
                continue
            renglones = _envolver(resto, caja[2] - caja[1], tam)
            while reparto and renglones and not renglones[0]:
                renglones.pop(0)          # la caja de continuación no empieza con renglón vacío
            cupo = int((caja[4] - caja[3]) // (tam * interlinea))
            reparto.append((caja, renglones[:cupo]))
            resto = "\n".join(renglones[cupo:])
        if not resto:
            return tam, reparto
        tam -= 0.5
    return None


def _acomodar(clave: str, texto: str):
    return _acomodar_caja(texto, CAJAS[clave], TAM_CAJA[clave], MINIMO.get(clave, TAM_MIN),
                          INTERLINEA.get(clave, 1.18))


def _ajustar_linea(texto: str, ancho: float, tam_max: float = TAM_LINEA):
    tam = tam_max
    while tam > TAM_MIN and stringWidth(texto, FUENTE, tam) > ancho:
        tam -= 0.5
    return tam if stringWidth(texto, FUENTE, tam) <= ancho else None


# ============================================================================ datos

def normalizar(datos: dict, mayusculas: bool = True) -> dict:
    """Limpia espacios, separa la fecha y, si se pide, pasa todo a MAYÚSCULAS."""
    d = {}
    for k in list(CAMPOS) + ["fecha", "dof"]:
        d[k] = _limpio(datos.get(k))
    for k in CAJAS:
        d[k] = _limpio_multilinea(datos.get(k))
    if mayusculas:
        for k in d:
            if k not in ("fecha", "dof") and k not in SIN_MAYUSCULAS:
                d[k] = d[k].upper()
    for clave, pref in (("fecha", "fecha"), ("dof", "dof")):
        partes = d[clave].split("-") if d[clave] else []
        if len(partes) == 3:  # AAAA-MM-DD (input type=date)
            d[f"{pref}_aaaa"], d[f"{pref}_mm"], d[f"{pref}_dd"] = partes
    return d


def validar(datos: dict) -> List[str]:
    """Lista de problemas; vacía si se puede generar."""
    errores = [f"Falta: {nombre}." for k, nombre in OBLIGATORIOS.items() if not datos.get(k)]
    for k in ("fecha", "dof"):
        if datos.get(k):
            try:
                date.fromisoformat(datos[k])
            except ValueError:
                errores.append(f"{NOMBRES_CAMPO[k]}: fecha inválida.")
    for k, (pag, x0, x1, top, bottom, _) in CAMPOS.items():
        if datos.get(k) and _ajustar_linea(datos[k], x1 - x0) is None:
            errores.append(f"{NOMBRES_CAMPO.get(k, k)}: el texto es demasiado largo para su recuadro.")
    for k, cajas in CAJAS.items():
        if datos.get(k) and _acomodar(k, datos[k]) is None:
            if k == "medidas":
                errores.append("Medidas, linderos y colindancias: no cabe en las páginas 2 y 3. "
                               "Pase el detalle al Anexo (página 4) y deje aquí un resumen.")
            elif k != "anx_colindancias":  # el anexo agrega hojas solo
                errores.append(f"{NOMBRES_CAMPO.get(k, k)}: el texto no cabe en su recuadro; resúmalo.")
    return errores


def hay_anexo(datos: dict) -> bool:
    return any(datos.get(k) for k in ("anx_superficie", "anx_medidas", "anx_colindancias"))


# ============================================================================ PDF

def _escribir_linea(c, texto, x0, x1, top, bottom, alin, alto_pag, tam_max=TAM_LINEA):
    tam = _ajustar_linea(texto, x1 - x0, tam_max) or TAM_MIN
    base = alto_pag - ((top + bottom) / 2 + tam * 0.35)
    c.setFont(FUENTE, tam)
    if alin == "centro":
        c.drawCentredString((x0 + x1) / 2, base, texto)
    else:
        c.drawString(x0, base, texto)


def _escribir_caja(c, renglones, caja, tam, alto_pag, centrado=False, interlinea=1.18):
    _, x0, x1, top, _ = caja
    c.setFont(FUENTE, tam)
    y = alto_pag - top - tam
    for r in renglones:
        if centrado:
            c.drawCentredString((x0 + x1) / 2, y, r)
        else:
            c.drawString(x0, y, r)
        y -= tam * interlinea


def _hojas_anexo(datos: dict):
    """Reparte las colindancias del anexo en tantas hojas como hagan falta. Devuelve (hojas, tam)."""
    texto = datos.get("anx_colindancias", "")
    _, x0, x1, top, bottom = CAJAS["anx_colindancias"][0]
    if not texto:
        return [[]], TAM_CAJA["anx_colindancias"]
    acomodo = _acomodar_caja(texto, CAJAS["anx_colindancias"], TAM_CAJA["anx_colindancias"])
    tam = acomodo[0] if acomodo else 8   # si no cabe en una hoja, se usan varias a 8 pt
    renglones = _envolver(texto, x1 - x0, tam)
    cupo = int((bottom - top) // (tam * 1.18))
    return [renglones[i:i + cupo] for i in range(0, len(renglones), cupo)], tam


def generar_pdf(datos_crudos: dict, ruta_salida: str, *, mayusculas: bool = True,
                incluir_anexo: bool | None = None, incluir_instructivo: bool = True) -> dict:
    """
    Llena la plantilla y guarda el PDF. Devuelve {"ok": True, "ruta", "paginas"} o
    {"ok": False, "errores": [...]}.
    incluir_anexo=None: se incluye la hoja de anexo solo si tiene datos.
    """
    datos = normalizar(datos_crudos, mayusculas)
    errores = validar(datos)
    if errores:
        return {"ok": False, "errores": errores}

    plantilla = PdfReader(ruta_plantilla())
    alto = float(plantilla.pages[0].mediabox.height)
    ancho = float(plantilla.pages[0].mediabox.width)
    if incluir_anexo is None:
        incluir_anexo = hay_anexo(datos)

    # Una capa de texto por página de la plantilla (las hojas extra del anexo se agregan después)
    capas = [io.BytesIO() for _ in range(4)]
    lienzos = [canvas.Canvas(b, pagesize=(ancho, alto)) for b in capas]

    for k, (pag, x0, x1, top, bottom, alin) in CAMPOS.items():
        if datos.get(k) and pag < 3:
            _escribir_linea(lienzos[pag], datos[k], x0, x1, top, bottom, alin, alto)
    for k in ("autorizados", "descripcion", "forma", "medidas"):
        if datos.get(k):
            tam, reparto = _acomodar(k, datos[k])
            for caja, renglones in reparto:
                _escribir_caja(lienzos[caja[0]], renglones, caja, tam, alto, k in CENTRADO,
                               INTERLINEA.get(k, 1.18))

    hojas_anexo, tam_anexo = _hojas_anexo(datos) if incluir_anexo else ([[]], TAM_CAJA["anx_colindancias"])
    for c in lienzos:
        c.save()

    def capa_anexo(i: int, renglones: List[str]) -> io.BytesIO:
        b = io.BytesIO()
        c = canvas.Canvas(b, pagesize=(ancho, alto))
        if i == 0:
            for k in ("anx_superficie", "anx_medidas"):
                if datos.get(k):
                    pag, x0, x1, top, bottom, alin = CAMPOS[k]
                    _escribir_linea(c, datos[k], x0, x1, top, bottom, alin, alto)
        if renglones:
            _escribir_caja(c, renglones, CAJAS["anx_colindancias"][0], tam_anexo, alto)
        c.save()
        return b

    salida = PdfWriter()

    def agregar(n_pag: int, capa: io.BytesIO | None):
        # Copia fresca de la plantilla: las hojas repetidas del anexo se funden por separado
        pagina = salida.add_page(PdfReader(ruta_plantilla()).pages[n_pag])
        if capa is not None:
            capa.seek(0)
            hojas = PdfReader(capa).pages
            if len(hojas):   # una capa sin texto (p. ej. anexo forzado y vacío) no trae página
                pagina.merge_page(hojas[0])

    for n in range(3):
        agregar(n, capas[n])
    if incluir_anexo:
        for i, renglones in enumerate(hojas_anexo):
            agregar(3, capa_anexo(i, renglones))
    if incluir_instructivo:
        agregar(4, None)

    salida.add_metadata({"/Title": f"Convenio de renuncia SRE-2022-084-006-A - {datos['nombre']}",
                         "/Producer": "Cotizador Notarial 116"})
    os.makedirs(os.path.dirname(ruta_salida) or ".", exist_ok=True)
    with open(ruta_salida, "wb") as f:
        salida.write(f)
    return {"ok": True, "ruta": ruta_salida, "paginas": len(salida.pages)}
