# ordenes_tab.py
# -*- coding: utf-8 -*-
"""
Pestaña "Órdenes de Trabajo" de la aplicación unificada.
Refactor directo de ot_app.py: la clase deja de ser una ventana (tk.Tk)
y pasa a ser un Frame incrustable en el Notebook principal.
Cambios respecto a ot_app.py:
  - El inicio de sesión se elimina de aquí (lo hace la app principal una sola vez).
  - Nuevo método público load_pdfs(paths, append=True) para recibir PDFs
    recién generados desde la pestaña del Cotizador.
Toda la lógica de negocio sigue intacta en ot_core.py.
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from decimal import Decimal
from typing import List, Dict, Any

import ot_core


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


def config_path() -> Path:
    return get_app_dir() / "OT_config.txt"


def default_master_folder_desktop() -> Path:
    return Path.home() / "Desktop" / "Órdenes de trabajo"


def load_or_ask_master_folder() -> Path:
    cfg = config_path()
    if cfg.exists():
        try:
            ruta_guardada = cfg.read_text(encoding="utf-8").strip()
            if ruta_guardada and Path(ruta_guardada).exists():
                return Path(ruta_guardada)
        except Exception:
            pass

    msg = (
        "CONFIGURACIÓN INICIAL (solo se pedirá una vez)\n\n"
        "¿Dónde deseas guardar la carpeta MAESTRA de 'Órdenes de trabajo'?\n\n"
        "Sí = Crear/usar carpeta en el Escritorio (Recomendado)\n"
        "No = Elegir otra carpeta"
    )
    use_default = messagebox.askyesno("Configuración inicial - Órdenes", msg)

    if use_default:
        ruta_maestra = default_master_folder_desktop()
    else:
        chosen = filedialog.askdirectory(title="Selecciona carpeta MAESTRA de 'Órdenes de trabajo'")
        if not chosen:
            raise RuntimeError("No se seleccionó carpeta maestra.")
        ruta_maestra = Path(chosen)

    ruta_maestra.mkdir(parents=True, exist_ok=True)
    cfg.write_text(str(ruta_maestra), encoding="utf-8")
    return ruta_maestra


def open_folder(path: Path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
    except Exception:
        pass


class ScrollableFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0, height=300)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.inner = ttk.Frame(canvas)

        self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")


class OrdenesTab(ttk.Frame):
    def __init__(self, parent, usuario: str):
        super().__init__(parent)
        self.usuario_actual = usuario

        self.app_dir = get_app_dir()
        self.ruta_maestra: Path = None  # type: ignore
        self.selected_pdfs: List[Path] = []
        self.rows: List[Dict[str, Any]] = []
        self.last_month_folder: Path = None  # type: ignore
        self.last_outputs: List[Path] = []

        self.expedicion_as_reexp = tk.BooleanVar(value=False)
        self.print_after = tk.BooleanVar(value=False)

        self._build_ui()

        try:
            self.ruta_maestra = load_or_ask_master_folder()
            self.master_label_var.set(f"Carpeta maestra: {self.ruta_maestra}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        membrete = self.app_dir / ot_core.MEMBRETE_FILENAME
        if not membrete.exists():
            messagebox.showwarning(
                "Membrete no encontrado",
                f"No se encontró el archivo '{ot_core.MEMBRETE_FILENAME}' junto al programa.\n"
                "Se generarán PDFs SIN membrete hasta que lo coloques en la misma carpeta."
            )

    # ---------------- API pública (puente desde el Cotizador) ----------------

    def load_pdfs(self, paths: List[str], append: bool = True):
        """Carga PDFs a la tabla de captura. Con append=True conserva los ya cargados."""
        nuevos = [Path(p) for p in paths if Path(p).exists()]
        if not nuevos:
            return
        if not append:
            self.selected_pdfs = []
            self.clear_rows()
        existentes = {r["pdf"] for r in self.rows}
        for p in nuevos:
            if p in existentes:
                continue
            self.selected_pdfs.append(p)
            self._add_pdf_row(p)
        self.status_var.set(f"{len(self.rows)} PDF(s) en captura.")

    # ---------------- UI ----------------

    def _build_ui(self):
        pad = 12
        self.master_label_var = tk.StringVar(value="Carpeta maestra: (cargando...)")
        self.status_var = tk.StringVar(value="")

        top = ttk.Frame(self, padding=pad)
        top.pack(fill="x")

        ttk.Label(top, textvariable=self.master_label_var, anchor="w").pack(fill="x")

        btns = ttk.Frame(top)
        btns.pack(fill="x", pady=(10, 0))

        ttk.Button(btns, text="Seleccionar PDF(s) de Cotización...", command=self.select_pdfs).pack(side="left")
        ttk.Button(btns, text="Cambiar carpeta maestra...", command=self.change_master_folder).pack(side="left", padx=(10, 0))

        opts = ttk.Frame(top)
        opts.pack(fill="x", pady=(14, 0))

        ttk.Checkbutton(
            opts,
            text="Tratar EXPEDICIÓN como REEXPEDICIÓN",
            variable=self.expedicion_as_reexp
        ).pack(side="left")

        ttk.Checkbutton(
            opts,
            text="Imprimir al finalizar",
            variable=self.print_after
        ).pack(side="left", padx=(18, 0))

        mid = ttk.Frame(self, padding=pad)
        mid.pack(fill="both", expand=True)

        ttk.Label(mid, text="Archivos seleccionados (captura datos por PDF):",
                  font=("Helvetica", 10, "bold"), anchor="w").pack(fill="x")

        self.scroll = ScrollableFrame(mid)
        self.scroll.pack(fill="both", expand=True, pady=(8, 0))

        self._build_header_row()

        bottom = ttk.Frame(self, padding=pad)
        bottom.pack(fill="x")

        ttk.Button(bottom, text="Generar Órdenes", command=self.generate).pack(side="left")
        ttk.Button(bottom, text="Abrir carpeta del mes", command=self.open_month_folder).pack(side="left", padx=(10, 0))
        ttk.Button(bottom, text="Imprimir últimas generadas", command=self.print_last_outputs).pack(side="left", padx=(10, 0))

        ttk.Label(bottom, textvariable=self.status_var, anchor="w").pack(side="left", padx=(18, 0), fill="x", expand=True)

    def _build_header_row(self):
        hdr = ttk.Frame(self.scroll.inner)
        hdr.pack(fill="x", pady=(0, 6))

        def H(txt, col, w):
            ttk.Label(hdr, text=txt, width=w, anchor="w",
                      font=("Helvetica", 10, "bold")).grid(row=0, column=col, sticky="w",
                                                           padx=(10 if col else 0, 0))

        H("PDF", 0, 26)
        H("Compareciente / Solicitante", 1, 20)
        H("Titular / Otorgante", 2, 20)
        H("Factura", 3, 7)
        H("RFC (si factura)", 4, 15)
        H("Desc. %", 5, 8)
        H("Detalle (qué se coteja/reexpide)", 6, 38)

        hdr.grid_columnconfigure(6, weight=1)

    def clear_rows(self):
        for w in list(self.scroll.inner.winfo_children()):
            w.destroy()
        self.rows = []
        self._build_header_row()

    def select_pdfs(self):
        files = filedialog.askopenfilenames(
            title="Selecciona uno o varios PDFs de cotización",
            filetypes=[("PDF", "*.pdf")]
        )
        if not files:
            return

        self.selected_pdfs = [Path(f) for f in files]
        self.clear_rows()

        for p in self.selected_pdfs:
            self._add_pdf_row(p)

        self.status_var.set(f"{len(self.selected_pdfs)} PDF(s) seleccionados.")

    def _add_pdf_row(self, pdf_path: Path):
        row = ttk.Frame(self.scroll.inner)
        row.pack(fill="x", pady=4)

        name_str = pdf_path.name
        if len(name_str) > 28:
            name_str = name_str[:25] + "..."

        ttk.Label(row, text=name_str, width=26, anchor="w").grid(row=0, column=0, sticky="w")

        comp_var = tk.StringVar(value="")
        otor_var = tk.StringVar(value="")
        fact_var = tk.BooleanVar(value=False)
        rfc_var = tk.StringVar(value="")
        desc_chk_var = tk.BooleanVar(value=False)
        desc_val_var = tk.StringVar(value="")
        det_var = tk.StringVar(value="")

        comp_entry = ttk.Entry(row, textvariable=comp_var, width=20)
        comp_entry.grid(row=0, column=1, sticky="w", padx=(10, 0))

        otor_entry = ttk.Entry(row, textvariable=otor_var, width=20)
        otor_entry.grid(row=0, column=2, sticky="w", padx=(10, 0))

        fact_chk = ttk.Checkbutton(row, variable=fact_var, command=lambda: self._toggle_state(rfc_entry, fact_var))
        fact_chk.grid(row=0, column=3, sticky="w", padx=(10, 0))

        rfc_entry = ttk.Entry(row, textvariable=rfc_var, width=15, state="disabled")
        rfc_entry.grid(row=0, column=4, sticky="w", padx=(10, 0))

        desc_frame = ttk.Frame(row)
        desc_frame.grid(row=0, column=5, sticky="w", padx=(10, 0))

        desc_entry = ttk.Entry(desc_frame, textvariable=desc_val_var, width=4, state="disabled")

        def toggle_desc(entry=desc_entry, var=desc_chk_var, val_var=desc_val_var):
            if var.get():
                entry.configure(state="normal")
                entry.focus_set()
            else:
                entry.configure(state="disabled")
                val_var.set("")

        desc_chk = ttk.Checkbutton(desc_frame, variable=desc_chk_var, command=toggle_desc)
        desc_chk.pack(side="left")
        desc_entry.pack(side="left", padx=(2, 0))
        ttk.Label(desc_frame, text="%").pack(side="left")

        det_entry = ttk.Entry(row, textvariable=det_var, width=38)
        det_entry.grid(row=0, column=6, sticky="we", padx=(10, 0))

        row.grid_columnconfigure(6, weight=1)

        self.rows.append({
            "pdf": pdf_path,
            "comp_var": comp_var,
            "otor_var": otor_var,
            "fact_var": fact_var,
            "rfc_var": rfc_var,
            "desc_chk_var": desc_chk_var,
            "desc_val_var": desc_val_var,
            "det_var": det_var,
            "comp_entry": comp_entry,
            "otor_entry": otor_entry,
            "rfc_entry": rfc_entry,
            "desc_entry": desc_entry,
            "det_entry": det_entry,
        })

    def _toggle_state(self, entry: ttk.Entry, var: tk.BooleanVar):
        if var.get():
            entry.configure(state="normal")
            entry.focus_set()
        else:
            entry.configure(state="disabled")

    def change_master_folder(self):
        chosen = filedialog.askdirectory(title="Selecciona nueva carpeta MAESTRA de 'Órdenes de trabajo'")
        if not chosen:
            return
        new_path = Path(chosen)
        try:
            new_path.mkdir(parents=True, exist_ok=True)
            config_path().write_text(str(new_path), encoding="utf-8")
            self.ruta_maestra = new_path
            self.master_label_var.set(f"Carpeta maestra: {self.ruta_maestra}")
            self.status_var.set("Carpeta maestra actualizada.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar carpeta maestra: {e}")

    def validate_inputs(self) -> bool:
        if not self.rows:
            messagebox.showerror("Error", "No has seleccionado PDFs.")
            return False

        for r in self.rows:
            comp = r["comp_var"].get().strip()
            otor = r["otor_var"].get().strip()
            det = r["det_var"].get().strip()
            fact = bool(r["fact_var"].get())
            rfc = r["rfc_var"].get().strip()

            desc_chk = bool(r["desc_chk_var"].get())
            desc_val = r["desc_val_var"].get().strip()

            if not comp:
                messagebox.showerror("Error", "Falta Compareciente/Solicitante en uno de los PDFs.")
                r["comp_entry"].focus_set()
                return False
            if not otor:
                messagebox.showerror("Error", "Falta Titular/Otorgante en uno de los PDFs.")
                r["otor_entry"].focus_set()
                return False
            if not det:
                messagebox.showerror("Error", "Falta Detalle en uno de los PDFs.")
                r["det_entry"].focus_set()
                return False
            if fact and not rfc:
                messagebox.showerror("Error", "Marcaste factura pero falta RFC en uno de los PDFs.")
                r["rfc_entry"].focus_set()
                return False

            if desc_chk:
                if not desc_val:
                    messagebox.showerror("Error", "Activaste el descuento en un PDF pero no pusiste el porcentaje.")
                    r["desc_entry"].focus_set()
                    return False
                try:
                    val = float(desc_val)
                    if not (0 < val <= 100):
                        raise ValueError
                except ValueError:
                    messagebox.showerror("Error", "El descuento debe ser un número válido mayor a 0 y hasta 100.")
                    r["desc_entry"].focus_set()
                    return False

        return True

    def generate(self):
        if not self.validate_inputs():
            return

        expedicion_como_reexp = bool(self.expedicion_as_reexp.get())
        total = len(self.rows)
        ok = 0
        failures = 0
        self.last_outputs = []

        self.status_var.set("Generando...")
        self.update_idletasks()

        for i, r in enumerate(self.rows, start=1):
            pdf_path: Path = r["pdf"]
            comp = r["comp_var"].get().strip()
            otor = r["otor_var"].get().strip()
            fact = bool(r["fact_var"].get())
            rfc = r["rfc_var"].get().strip()
            det = r["det_var"].get().strip()

            desc_val = None
            if r["desc_chk_var"].get():
                try:
                    desc_val = Decimal(r["desc_val_var"].get().strip())
                except Exception:
                    pass

            self.status_var.set(f"Procesando {i}/{total}: {pdf_path.name}")
            self.update_idletasks()

            rec = ot_core.generate_order_from_pdf(
                pdf_path,
                ruta_maestra=self.ruta_maestra,
                compareciente=comp,
                otorgante=otor,
                requiere_factura=fact,
                rfc=rfc,
                detalle=det,
                expedicion_como_reexpedicion=expedicion_como_reexp,
                app_dir=self.app_dir,
                usuario=self.usuario_actual,
                descuento_porcentaje=desc_val
            )

            if rec.get("errors"):
                failures += 1
            else:
                ok += 1
                out_pdf = rec.get("output_pdf")
                if out_pdf:
                    p = Path(out_pdf)
                    self.last_outputs.append(p)
                    self.last_month_folder = p.parent

        msg = f"Listo.\n\nÉxitos: {ok}\nCon errores: {failures}"
        self.status_var.set("Listo.")
        messagebox.showinfo("Resultado", msg)

        if self.print_after.get() and self.last_outputs:
            self.print_last_outputs()

    def open_month_folder(self):
        if self.last_month_folder and self.last_month_folder.exists():
            open_folder(self.last_month_folder)
        else:
            messagebox.showinfo("Info", "Aún no hay carpeta del mes para abrir (genera primero).")

    def print_last_outputs(self):
        if not self.last_outputs:
            messagebox.showinfo("Info", "No hay PDFs generados recientemente para imprimir.")
            return

        if os.name != "nt":
            messagebox.showinfo("Info", "La impresión directa está implementada para Windows.")
            return

        enviados, fallidos = [], []
        for p in self.last_outputs:
            (enviados if ot_core.print_pdf_windows(p) else fallidos).append(p)

        if not fallidos:
            messagebox.showinfo("Impresión",
                                f"Se enviaron {len(enviados)} documento(s) a la impresora predeterminada.")
        else:
            messagebox.showwarning(
                "Impresión parcial",
                f"Enviados: {len(enviados)}. No se pudieron enviar: {len(fallidos)}.\n\n"
                "El visor de PDF predeterminado no admite impresión automática.\n"
                "Se abrirán esos PDFs: imprímelos con Ctrl+P.")
            for p in fallidos:
                try:
                    os.startfile(str(p))  # type: ignore
                except Exception:
                    pass
