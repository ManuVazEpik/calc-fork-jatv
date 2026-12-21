# sre_api.py
# -*- coding: utf-8 -*-
"""
Funciones de la pestaña "🌐 SRE" (formato SRE-2022-084-006-A) para la interfaz HTML.
app.py las expone a la página junto con las de cotejo_api.py.

Archivos que se crean junto al programa (no se suben al repositorio):
  SRE_config.txt      carpeta maestra donde se guardan los formatos llenados
  SRE_predeterminados.json  datos que casi siempre son los mismos (domicilio para
                            notificaciones, lugar y personas autorizadas)
Dentro de la carpeta maestra: <Mes AAAA>/SRE_<NOMBRE>_<fecha>.pdf y
_capturas/<Mes AAAA>/... .json con los datos, para volver a cargarlos.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import cotejo_core
import ot_core
import sre_core

CONFIG = "SRE_config.txt"
PREDETERMINADOS = "SRE_predeterminados.json"
CAMPOS_PREDETERMINADOS = ("lugar", "autorizados", "dom_calle", "dom_num_ext", "dom_num_int", "dom_colonia",
                          "dom_municipio", "dom_cp", "dom_estado", "dom_localidad", "dom_calle_posterior",
                          "dom_entre_calles")


def _app_dir() -> Path:
    return Path(cotejo_core.obtener_dir_app())


class SreApi:
    """Se mezcla con CotejoApi en app.py. Usa self._elegir_carpeta y self._elegir_json si existen."""

    _elegir_carpeta: Optional[Callable[[str], Optional[str]]] = None
    _elegir_json: Optional[Callable[[str], Optional[str]]] = None
    _ultimo_sre: Optional[str] = None

    # ------------------------------------------------------------ configuración
    def _sre_carpeta(self) -> Optional[str]:
        cfg = _app_dir() / CONFIG
        try:
            ruta = cfg.read_text(encoding="utf-8").strip() if cfg.exists() else ""
        except Exception:
            ruta = ""
        return ruta if ruta and Path(ruta).is_dir() else None

    def sre_estado(self) -> dict:
        cfg = _app_dir() / PREDETERMINADOS
        try:
            pred = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
        except Exception:
            pred = {}
        pred = {k: str(pred.get(k, "")) for k in CAMPOS_PREDETERMINADOS if pred.get(k)}
        return {"ok": True, "carpeta": self._sre_carpeta(), "predeterminados": pred,
                "plantilla_ok": os.path.exists(sre_core.ruta_plantilla())}

    def sre_configurar_carpeta(self, modo: str) -> dict:
        if modo == "escritorio":
            ruta = str(Path.home() / "Desktop" / "Formatos SRE")
        elif modo == "elegir":
            if self._elegir_carpeta is None:
                return {"ok": False, "error": "No hay diálogo de carpetas disponible."}
            ruta = self._elegir_carpeta("Selecciona la carpeta MAESTRA de los formatos SRE")
            if not ruta:
                return {"ok": False, "cancelado": True, "error": ""}
        else:
            return {"ok": False, "error": f"Modo desconocido: {modo}"}
        try:
            Path(ruta).mkdir(parents=True, exist_ok=True)
            (_app_dir() / CONFIG).write_text(ruta, encoding="utf-8")
        except Exception as e:
            return {"ok": False, "error": f"No se pudo crear o guardar la carpeta: {e}"}
        return {"ok": True, "ruta": ruta}

    def sre_guardar_predeterminados(self, datos: dict) -> dict:
        pred = {k: str((datos or {}).get(k, "")).strip() for k in CAMPOS_PREDETERMINADOS}
        try:
            (_app_dir() / PREDETERMINADOS).write_text(json.dumps(pred, ensure_ascii=False, indent=2),
                                                      encoding="utf-8")
        except Exception as e:
            return {"ok": False, "error": f"No se pudieron guardar los predeterminados: {e}"}
        return {"ok": True, "guardados": sum(1 for v in pred.values() if v)}

    # ---------------------------------------------------------------- generar
    def sre_validar(self, datos: dict, mayusculas: bool = True) -> dict:
        errores = sre_core.validar(sre_core.normalizar(datos or {}, bool(mayusculas)))
        return {"ok": not errores, "errores": errores}

    def sre_generar(self, datos: dict, opciones: Optional[dict] = None) -> dict:
        opciones = opciones or {}
        carpeta = self._sre_carpeta()
        if not carpeta:
            return {"ok": False, "errores": ["Configure primero la carpeta de los formatos SRE."]}
        ahora = datetime.now()
        mes = ot_core.month_folder_name(ahora)
        base = f"SRE_{ot_core.normalize_for_filename(datos.get('nombre') or 'SIN_NOMBRE')}_{ahora:%Y%m%d_%H%M%S}"
        carpeta_mes = Path(carpeta) / mes
        carpeta_mes.mkdir(parents=True, exist_ok=True)
        ruta_pdf = str(ot_core.safe_output_path(carpeta_mes, base, ".pdf"))
        anexo = opciones.get("anexo", "auto")
        try:
            r = sre_core.generar_pdf(
                datos, ruta_pdf, mayusculas=bool(opciones.get("mayusculas", True)),
                incluir_anexo=None if anexo == "auto" else bool(anexo),
                incluir_instructivo=bool(opciones.get("instructivo", True)))
        except PermissionError:
            return {"ok": False, "errores": ["Cierre el PDF si lo tiene abierto e intente de nuevo."]}
        except Exception as e:
            return {"ok": False, "errores": [f"No se pudo generar el PDF: {e}"]}
        if not r["ok"]:
            return r
        # Guardar la captura para poder corregirla y regenerar después
        try:
            dir_json = Path(carpeta) / "_capturas" / mes
            dir_json.mkdir(parents=True, exist_ok=True)
            with open(dir_json / (Path(ruta_pdf).stem + ".json"), "w", encoding="utf-8") as f:
                json.dump({"formato": "SRE-2022-084-006-A", "datos": datos, "opciones": opciones,
                           "pdf": ruta_pdf, "creado": ahora.isoformat(timespec="seconds")},
                          f, ensure_ascii=False, indent=2)
        except Exception:
            pass  # el PDF ya quedó; la captura es solo de apoyo
        self._ultimo_sre = ruta_pdf
        return {**r, "ok": True}

    def sre_cargar_captura(self) -> dict:
        if self._elegir_json is None:
            return {"ok": False, "error": "No hay diálogo de archivos disponible."}
        inicio = self._sre_carpeta()
        ruta = self._elegir_json(str(Path(inicio) / "_capturas") if inicio else "")
        if not ruta:
            return {"ok": False, "cancelado": True, "error": ""}
        try:
            with open(ruta, encoding="utf-8") as f:
                c = json.load(f)
        except Exception as e:
            return {"ok": False, "error": f"No se pudo leer la captura: {e}"}
        if c.get("formato") != "SRE-2022-084-006-A" or not isinstance(c.get("datos"), dict):
            return {"ok": False, "error": "Ese archivo no es una captura del formato SRE."}
        return {"ok": True, "datos": c["datos"], "opciones": c.get("opciones") or {}}

    def sre_abrir_carpeta(self) -> dict:
        ruta = os.path.dirname(self._ultimo_sre) if self._ultimo_sre and os.path.exists(self._ultimo_sre) \
            else self._sre_carpeta()
        if not ruta:
            return {"ok": False, "error": "Todavía no hay carpeta configurada."}
        cotejo_core.abrir_pdf(ruta)   # abre carpetas igual que archivos
        return {"ok": True, "ruta": ruta}
