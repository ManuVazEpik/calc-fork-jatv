# cotejo_api.py
# -*- coding: utf-8 -*-
"""
Funciones del Cotejador (cotización de cotejos/copias y órdenes de trabajo)
para la interfaz HTML del programa principal (cotizador-isai/app.py).

No tiene interfaz propia: la pestaña "Cotejos" y la pestaña "Órdenes de trabajo"
del HTML llaman a estos métodos a través de pywebview. Los cálculos y los PDF
siguen viviendo en cotejo_core.py y ot_core.py, sin cambios.

Cada método devuelve un dict con "ok": True/False; si es False trae "error"
(texto listo para mostrar al usuario).

Los diálogos para elegir carpetas o PDFs los pone quien crea la API
(app.py, con las ventanas nativas de pywebview), para que este módulo no
dependa de ninguna librería de interfaz.
"""

from __future__ import annotations

import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable, List, Optional

import cotejo_core
import ot_core

NOMBRE_CONFIG_ORDENES = "OT_config.txt"


def _app_dir() -> Path:
    """Carpeta del programa: junto al .exe, o la carpeta de este archivo en desarrollo."""
    return Path(cotejo_core.obtener_dir_app())


def _escritorio(*partes: str) -> str:
    return str(Path.home().joinpath("Desktop", *partes))


def _abrir_carpeta(ruta: str) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            os.system(f'open "{ruta}"')
        else:
            os.system(f'xdg-open "{ruta}"')
    except Exception:
        pass


def _error(texto: str) -> dict:
    return {"ok": False, "error": texto}


class CotejoApi:
    def __init__(self,
                 elegir_carpeta: Optional[Callable[[str], Optional[str]]] = None,
                 elegir_pdfs: Optional[Callable[[], List[str]]] = None):
        # Callbacks de diálogo (los pone app.py). Con None, el método avisa que no hay diálogo.
        self._elegir_carpeta = elegir_carpeta
        self._elegir_pdfs = elegir_pdfs
        self._usuario = ""
        self._ultimo_pdf_cotizacion: Optional[str] = None
        self._ultimas_ordenes: List[str] = []

    # ------------------------------------------------------------------ estado

    def _ruta_ordenes(self) -> Optional[str]:
        cfg = _app_dir() / NOMBRE_CONFIG_ORDENES
        if cfg.exists():
            try:
                ruta = cfg.read_text(encoding="utf-8").strip()
                if ruta and Path(ruta).is_dir():
                    return ruta
            except Exception:
                pass
        return None

    def _guardar_ruta_ordenes(self, ruta: str) -> None:
        Path(ruta).mkdir(parents=True, exist_ok=True)
        (_app_dir() / NOMBRE_CONFIG_ORDENES).write_text(ruta, encoding="utf-8")

    def estado(self) -> dict:
        """Lo que la interfaz necesita para pintarse: usuario, carpetas, membrete y tarifa de desempaste."""
        return {
            "ok": True,
            "usuario": self._usuario,
            "carpeta_cotizaciones": cotejo_core.leer_ruta_guardada(),
            "carpeta_ordenes": self._ruta_ordenes(),
            "membrete_ok": (_app_dir() / ot_core.MEMBRETE_FILENAME).exists(),
            "membrete": ot_core.MEMBRETE_FILENAME,
            "tarifa_desempaste": cotejo_core.TARIFA_DESEMPASTE_UNIDAD,
            "dialogos": self._elegir_carpeta is not None,
        }

    def fijar_usuario(self, nombre: str) -> dict:
        nombre = (nombre or "").strip()
        if not nombre:
            return _error("Escriba su nombre completo: queda registrado en los PDF y en los nombres de archivo.")
        self._usuario = nombre
        return {"ok": True, "usuario": nombre}

    # ---------------------------------------------------------------- carpetas

    def configurar_carpeta(self, tipo: str, modo: str) -> dict:
        """
        tipo: 'cotizaciones' | 'ordenes'
        modo: 'escritorio' (crea/usa la carpeta en el Escritorio) | 'elegir' (diálogo)
        """
        if tipo not in ("cotizaciones", "ordenes"):
            return _error(f"Tipo de carpeta desconocido: {tipo}")
        if modo == "escritorio":
            ruta = _escritorio("Cotizaciones" if tipo == "cotizaciones" else "Órdenes de trabajo")
        elif modo == "elegir":
            if self._elegir_carpeta is None:
                return _error("No hay diálogo de carpetas disponible.")
            titulo = ("Selecciona carpeta MAESTRA de 'Cotizaciones'" if tipo == "cotizaciones"
                      else "Selecciona carpeta MAESTRA de 'Órdenes de trabajo'")
            ruta = self._elegir_carpeta(titulo)
            if not ruta:
                return {"ok": False, "cancelado": True, "error": ""}
        else:
            return _error(f"Modo desconocido: {modo}")
        try:
            if tipo == "cotizaciones":
                cotejo_core.guardar_ruta(ruta)
            else:
                self._guardar_ruta_ordenes(ruta)
        except Exception as e:
            return _error(f"No se pudo crear o guardar la carpeta: {e}")
        return {"ok": True, "ruta": ruta}

    def abrir_carpeta(self, tipo: str) -> dict:
        """Abre la carpeta del mes del último PDF generado, o la carpeta maestra."""
        if tipo == "cotizaciones":
            if self._ultimo_pdf_cotizacion and os.path.exists(self._ultimo_pdf_cotizacion):
                ruta = os.path.dirname(self._ultimo_pdf_cotizacion)
            else:
                ruta = cotejo_core.leer_ruta_guardada()
        else:
            if self._ultimas_ordenes and os.path.exists(self._ultimas_ordenes[-1]):
                ruta = os.path.dirname(self._ultimas_ordenes[-1])
            else:
                ruta = self._ruta_ordenes()
        if not ruta:
            return _error("Todavía no hay carpeta configurada.")
        _abrir_carpeta(ruta)
        return {"ok": True, "ruta": ruta}

    # ----------------------------------------------------------------- cotejos

    @staticmethod
    def _validar_cotejo(items, descuento, desempastes):
        limpios = []
        for i, it in enumerate(items or [], start=1):
            tipo = str(it.get("tipo", "")).upper()
            if tipo not in ("COTEJO", "EXPEDICIÓN"):
                return None, f"Documento {i}: tipo inválido ({tipo})."
            try:
                pags, cant = int(it.get("paginas")), int(it.get("cantidad"))
            except (TypeError, ValueError):
                return None, f"Documento {i}: páginas y cantidad deben ser números enteros."
            if pags < 0 or cant < 0:
                return None, f"Documento {i}: páginas y cantidad no pueden ser negativas."
            limpios.append({"tipo": tipo, "paginas": pags, "cantidad": cant})
        try:
            descuento = float(descuento or 0)
            desempastes = int(desempastes or 0)
        except (TypeError, ValueError):
            return None, "Descuento y desempaste deben ser números."
        if not 0 <= descuento <= 100:
            return None, "El descuento debe estar entre 0 y 100."
        if not 0 <= desempastes <= 100:
            return None, "El desempaste debe ser un entero entre 0 y 100."
        if not limpios and desempastes == 0:
            return None, "Agregue al menos un documento (o unidades de desempaste)."
        return (limpios, descuento, desempastes), None

    def cotejo_calcular(self, items, persona_moral, descuento=0, desempastes=0) -> dict:
        datos, err = self._validar_cotejo(items, descuento, desempastes)
        if err:
            return _error(err)
        limpios, descuento, desempastes = datos
        res = cotejo_core.construir_resultados(limpios, bool(persona_moral), descuento, desempastes)
        totales = {k: round(sum(r[k] for r in res), 2)
                   for k in ("subtotal", "iva", "total", "ret_iva", "ret_isr", "neto")}
        totales["bruto"] = round(sum(r["subtotal_bruto"] for r in res), 2)
        return {"ok": True, "resultados": res, "totales": totales, "descuento": descuento}

    def cotejo_generar(self, items, persona_moral, descuento=0, desempastes=0) -> dict:
        if not self._usuario:
            return _error("Falta el nombre del usuario.")
        ruta_maestra = cotejo_core.leer_ruta_guardada()
        if not ruta_maestra:
            return _error("Configure primero la carpeta de Cotizaciones.")
        calc = self.cotejo_calcular(items, persona_moral, descuento, desempastes)
        if not calc["ok"]:
            return calc
        try:
            ruta = cotejo_core.generar_pdf(calc["resultados"], ruta_maestra, bool(persona_moral),
                                           self._usuario, calc["descuento"])
        except PermissionError:
            return _error("Cierre el PDF si lo tiene abierto e intente de nuevo.")
        except Exception as e:
            return _error(f"No se pudo generar el PDF: {e}")
        self._ultimo_pdf_cotizacion = ruta
        return {"ok": True, "ruta": ruta, "totales": calc["totales"]}

    # -------------------------------------------------------------- abrir/imprimir

    def abrir_pdf(self, ruta: str) -> dict:
        return {"ok": True} if cotejo_core.abrir_pdf(ruta) else _error("No se pudo abrir el PDF.")

    def imprimir_pdfs(self, rutas: List[str]) -> dict:
        """Envía a la impresora predeterminada; los que no se puedan, se abren para imprimir con Ctrl+P."""
        enviados, abiertos = 0, 0
        for r in rutas or []:
            if cotejo_core.imprimir_pdf(r):
                enviados += 1
            elif cotejo_core.abrir_pdf(r):
                abiertos += 1
        return {"ok": True, "enviados": enviados, "abiertos": abiertos}

    # ------------------------------------------------------------------ órdenes

    def ordenes_elegir_pdfs(self) -> dict:
        if self._elegir_pdfs is None:
            return _error("No hay diálogo de archivos disponible.")
        rutas = self._elegir_pdfs() or []
        return {"ok": True, "rutas": [r for r in rutas if os.path.exists(r)]}

    def ordenes_generar(self, filas, expedicion_como_reexpedicion=False) -> dict:
        """
        filas: [{pdf, compareciente, otorgante, factura, rfc, descuento (None o número), detalle}]
        Devuelve un resultado por fila: {pdf, ok, salida | errores}.
        """
        if not self._usuario:
            return _error("Falta el nombre del usuario.")
        ruta_maestra = self._ruta_ordenes()
        if not ruta_maestra:
            return _error("Configure primero la carpeta de Órdenes de trabajo.")
        if not filas:
            return _error("No hay PDFs de cotización cargados.")

        # Misma validación que la versión anterior, antes de generar nada
        for i, f in enumerate(filas, start=1):
            nombre = os.path.basename(f.get("pdf", "")) or f"renglón {i}"
            for campo, texto in (("compareciente", "Compareciente/Solicitante"),
                                 ("otorgante", "Titular/Otorgante"), ("detalle", "Detalle")):
                if not str(f.get(campo) or "").strip():
                    return _error(f"Falta {texto} en {nombre}.")
            if f.get("factura") and not str(f.get("rfc") or "").strip():
                return _error(f"Marcó factura pero falta el RFC en {nombre}.")
            d = f.get("descuento")
            if d not in (None, ""):
                try:
                    if not 0 < float(d) <= 100:
                        raise ValueError
                except (TypeError, ValueError):
                    return _error(f"El descuento de {nombre} debe ser mayor a 0 y hasta 100.")
            if not os.path.exists(f.get("pdf", "")):
                return _error(f"No se encontró el archivo {nombre}.")

        resultados, self._ultimas_ordenes = [], []
        for f in filas:
            d = f.get("descuento")
            try:
                desc = Decimal(str(d)) if d not in (None, "") else None
            except InvalidOperation:
                desc = None
            rec = ot_core.generate_order_from_pdf(
                Path(f["pdf"]), ruta_maestra=Path(ruta_maestra),
                compareciente=str(f.get("compareciente", "")), otorgante=str(f.get("otorgante", "")),
                requiere_factura=bool(f.get("factura")), rfc=str(f.get("rfc") or ""),
                detalle=str(f.get("detalle", "")),
                expedicion_como_reexpedicion=bool(expedicion_como_reexpedicion),
                app_dir=_app_dir(), usuario=self._usuario, descuento_porcentaje=desc)
            if rec.get("errors"):
                resultados.append({"pdf": f["pdf"], "ok": False, "errores": rec["errors"]})
            else:
                self._ultimas_ordenes.append(rec["output_pdf"])
                resultados.append({"pdf": f["pdf"], "ok": True, "salida": rec["output_pdf"],
                                   "fecha_prevista": rec.get("fecha_prevista")})
        return {"ok": True, "resultados": resultados,
                "exitos": sum(r["ok"] for r in resultados),
                "errores": sum(not r["ok"] for r in resultados)}

    def ordenes_imprimir_ultimas(self) -> dict:
        if not self._ultimas_ordenes:
            return _error("No hay órdenes generadas recientemente para imprimir.")
        return self.imprimir_pdfs(self._ultimas_ordenes)
