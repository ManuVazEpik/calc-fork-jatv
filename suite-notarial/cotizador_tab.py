# cotizador_tab.py
# -*- coding: utf-8 -*-
"""
Pestaña "Cotizador" de la aplicación unificada de la Notaría 116.
Versión GUI del antiguo Cotejo.py (consola), con dos opciones nuevas:
  - Descuento (%) sobre honorarios (checkbox + campo 0-100).
  - Desempaste de protocolo (checkbox + campo 0-100, $240.00 + IVA c/u).
La lógica de cálculo y el PDF viven en cotejo_core.py.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import cotejo_core


def _abrir_carpeta(path: str) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
    except Exception:
        pass


class CotizadorTab(ttk.Frame):
    def __init__(self, parent, usuario: str, on_pdf_generado=None):
        """
        on_pdf_generado: callback opcional (ruta_pdf: str) -> None.
        La app principal lo usa para cargar el PDF en la pestaña de Órdenes.
        """
        super().__init__(parent, padding=12)
        self.usuario = usuario
        self.on_pdf_generado = on_pdf_generado
        self.ruta_maestra = None
        self.ultimo_pdf = None

        # Variables de configuración
        self.pm_var = tk.BooleanVar(value=False)
        self.desc_chk_var = tk.BooleanVar(value=False)
        self.desc_val_var = tk.StringVar(value="")
        self.desemp_chk_var = tk.BooleanVar(value=False)
        self.desemp_val_var = tk.StringVar(value="")

        # Variables de captura de documento
        self.tipo_var = tk.StringVar(value="COTEJO")
        self.pags_var = tk.StringVar(value="")
        self.cant_var = tk.StringVar(value="")

        self._build_ui()
        self._cargar_ruta_maestra()

    # ---------------- Ruta maestra ----------------

    def _cargar_ruta_maestra(self):
        ruta = cotejo_core.leer_ruta_guardada()
        if ruta is None:
            usar_default = messagebox.askyesno(
                "Configuración inicial - Cotizador",
                "¿Dónde deseas guardar la carpeta MAESTRA de 'Cotizaciones'?\n\n"
                "Sí = Crear/usar carpeta 'Cotizaciones' en el Escritorio (Recomendado)\n"
                "No = Elegir otra carpeta"
            )
            if usar_default:
                ruta = os.path.join(os.path.expanduser("~"), "Desktop", "Cotizaciones")
            else:
                elegida = filedialog.askdirectory(title="Selecciona carpeta MAESTRA de 'Cotizaciones'")
                ruta = elegida or os.path.join(os.path.expanduser("~"), "Desktop", "Cotizaciones")
            try:
                cotejo_core.guardar_ruta(ruta)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo crear/guardar la carpeta: {e}")
                return
        self.ruta_maestra = ruta
        self.ruta_label_var.set(f"Carpeta maestra: {ruta}")

    def _cambiar_ruta_maestra(self):
        elegida = filedialog.askdirectory(title="Selecciona nueva carpeta MAESTRA de 'Cotizaciones'")
        if not elegida:
            return
        try:
            cotejo_core.guardar_ruta(elegida)
            self.ruta_maestra = elegida
            self.ruta_label_var.set(f"Carpeta maestra: {elegida}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar la carpeta: {e}")

    # ---------------- UI ----------------

    def _build_ui(self):
        self.ruta_label_var = tk.StringVar(value="Carpeta maestra: (cargando...)")
        self.status_var = tk.StringVar(value="")

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, textvariable=self.ruta_label_var, anchor="w").pack(side="left", fill="x", expand=True)
        ttk.Button(top, text="Cambiar carpeta...", command=self._cambiar_ruta_maestra).pack(side="right")

        # --- Configuración de la cotización ---
        conf = ttk.LabelFrame(self, text="Configuración de la cotización", padding=10)
        conf.pack(fill="x", pady=(12, 0))

        ttk.Checkbutton(conf, text="Factura para Persona Moral (aplica retenciones)",
                        variable=self.pm_var).grid(row=0, column=0, sticky="w", columnspan=4)

        # Descuento
        ttk.Checkbutton(conf, text="Aplicar DESCUENTO",
                        variable=self.desc_chk_var,
                        command=lambda: self._toggle(self.desc_entry, self.desc_chk_var, self.desc_val_var)
                        ).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.desc_entry = ttk.Entry(conf, textvariable=self.desc_val_var, width=6, state="disabled")
        self.desc_entry.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(8, 0))
        ttk.Label(conf, text="%  (0 a 100, sobre honorarios antes de IVA)").grid(
            row=1, column=2, sticky="w", padx=(4, 0), pady=(8, 0))

        # Desempaste
        ttk.Checkbutton(conf, text="DESEMPASTE de protocolo",
                        variable=self.desemp_chk_var,
                        command=lambda: self._toggle(self.desemp_entry, self.desemp_chk_var, self.desemp_val_var)
                        ).grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.desemp_entry = ttk.Entry(conf, textvariable=self.desemp_val_var, width=6, state="disabled")
        self.desemp_entry.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
        ttk.Label(conf, text=f"unidades (0 a 100)  x  ${cotejo_core.TARIFA_DESEMPASTE_UNIDAD:,.2f} + IVA c/u").grid(
            row=2, column=2, sticky="w", padx=(4, 0), pady=(6, 0))

        # --- Captura de documentos ---
        cap = ttk.LabelFrame(self, text="Documentos a cotizar", padding=10)
        cap.pack(fill="both", expand=True, pady=(12, 0))

        fila = ttk.Frame(cap)
        fila.pack(fill="x")
        ttk.Label(fila, text="Tipo:").pack(side="left")
        ttk.Combobox(fila, textvariable=self.tipo_var, values=["COTEJO", "EXPEDICIÓN"],
                     state="readonly", width=12).pack(side="left", padx=(4, 12))
        ttk.Label(fila, text="Páginas:").pack(side="left")
        ttk.Entry(fila, textvariable=self.pags_var, width=7).pack(side="left", padx=(4, 12))
        self.cant_label = ttk.Label(fila, text="Tantos (copias):")
        self.cant_label.pack(side="left")
        ttk.Entry(fila, textvariable=self.cant_var, width=7).pack(side="left", padx=(4, 12))
        ttk.Button(fila, text="Agregar documento", command=self._agregar_documento).pack(side="left")

        self.tipo_var.trace_add("write", lambda *_: self.cant_label.configure(
            text="Tantos (copias):" if self.tipo_var.get() == "COTEJO" else "Testimonios:"))

        cols = ("num", "tipo", "pags", "cant")
        self.tree = ttk.Treeview(cap, columns=cols, show="headings", height=8)
        for cid, txt, w in (("num", "#", 40), ("tipo", "Tipo", 140),
                            ("pags", "Páginas", 90), ("cant", "Cantidad", 90)):
            self.tree.heading(cid, text=txt)
            self.tree.column(cid, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(10, 0))

        btns = ttk.Frame(cap)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="Eliminar seleccionado", command=self._eliminar_seleccion).pack(side="left")
        ttk.Button(btns, text="Limpiar todo", command=self._limpiar).pack(side="left", padx=(10, 0))

        # --- Acciones ---
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(12, 0))
        ttk.Button(bottom, text="Vista previa de totales", command=self._vista_previa).pack(side="left")
        ttk.Button(bottom, text="GENERAR COTIZACIÓN (PDF)", command=self._generar).pack(side="left", padx=(10, 0))
        ttk.Button(bottom, text="Abrir carpeta del mes", command=self._abrir_mes).pack(side="left", padx=(10, 0))
        ttk.Label(bottom, textvariable=self.status_var, anchor="w").pack(side="left", padx=(16, 0),
                                                                         fill="x", expand=True)

    @staticmethod
    def _toggle(entry: ttk.Entry, chk_var: tk.BooleanVar, val_var: tk.StringVar):
        if chk_var.get():
            entry.configure(state="normal")
            entry.focus_set()
        else:
            entry.configure(state="disabled")
            val_var.set("")

    # ---------------- Captura ----------------

    def _agregar_documento(self):
        try:
            pags = int(self.pags_var.get().strip())
            cant = int(self.cant_var.get().strip())
            if pags < 0 or cant < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Páginas y Cantidad deben ser enteros mayores o iguales a 0.")
            return
        num = len(self.tree.get_children()) + 1
        self.tree.insert("", "end", values=(num, self.tipo_var.get(), pags, cant))
        self.pags_var.set("")
        self.cant_var.set("")
        self.status_var.set(f"{num} documento(s) capturado(s).")

    def _eliminar_seleccion(self):
        for iid in self.tree.selection():
            self.tree.delete(iid)
        self._renumerar()

    def _limpiar(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.status_var.set("")

    def _renumerar(self):
        for i, iid in enumerate(self.tree.get_children(), start=1):
            vals = list(self.tree.item(iid, "values"))
            vals[0] = i
            self.tree.item(iid, values=vals)

    def _leer_items(self) -> list:
        items = []
        for iid in self.tree.get_children():
            _, tipo, pags, cant = self.tree.item(iid, "values")
            items.append({"tipo": tipo, "paginas": int(pags), "cantidad": int(cant)})
        return items

    # ---------------- Validación de opciones ----------------

    def _leer_opciones(self):
        """Devuelve (descuento_pct, desempastes) validados, o None si hay error."""
        descuento = 0.0
        if self.desc_chk_var.get():
            try:
                descuento = float(self.desc_val_var.get().strip())
                if not (0 <= descuento <= 100):
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "El descuento debe ser un número entre 0 y 100.")
                self.desc_entry.focus_set()
                return None

        desempastes = 0
        if self.desemp_chk_var.get():
            try:
                desempastes = int(self.desemp_val_var.get().strip())
                if not (0 <= desempastes <= 100):
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "El desempaste debe ser un entero entre 0 y 100.")
                self.desemp_entry.focus_set()
                return None

        return descuento, desempastes

    def _calcular(self):
        """Devuelve (resultados, descuento) o None si no hay nada que calcular."""
        items = self._leer_items()
        opciones = self._leer_opciones()
        if opciones is None:
            return None
        descuento, desempastes = opciones
        if not items and desempastes == 0:
            messagebox.showinfo("Sin datos", "Agrega al menos un documento (o unidades de desempaste).")
            return None
        resultados = cotejo_core.construir_resultados(items, self.pm_var.get(), descuento, desempastes)
        return resultados, descuento

    # ---------------- Acciones ----------------

    def _vista_previa(self):
        calc = self._calcular()
        if calc is None:
            return
        resultados, descuento = calc
        sub = sum(r["subtotal"] for r in resultados)
        iva = sum(r["iva"] for r in resultados)
        neto = sum(r["neto"] for r in resultados)
        lineas = [f"{r['doc_num']}. {r['tipo']}: neto ${r['neto']:,.2f}" for r in resultados]
        extra = f"\nDescuento aplicado: {descuento:g}%" if descuento > 0 else ""
        messagebox.showinfo(
            "Vista previa",
            "\n".join(lineas) + extra +
            f"\n\nSubtotal: ${sub:,.2f}\nIVA: ${iva:,.2f}\nNETO GENERAL: ${neto:,.2f}"
        )

    def _generar(self):
        if not self.ruta_maestra:
            messagebox.showerror("Error", "No hay carpeta maestra configurada.")
            return
        calc = self._calcular()
        if calc is None:
            return
        resultados, descuento = calc
        try:
            ruta_pdf = cotejo_core.generar_pdf(resultados, self.ruta_maestra,
                                               self.pm_var.get(), self.usuario, descuento)
        except PermissionError:
            messagebox.showerror("Error", "Cierra el archivo PDF si lo tienes abierto e intenta de nuevo.")
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el PDF:\n{e}")
            return

        self.ultimo_pdf = ruta_pdf
        self.status_var.set(f"PDF generado: {ruta_pdf}")
        self._dialogo_post_generacion(ruta_pdf)

    def _dialogo_post_generacion(self, ruta_pdf: str):
        """Un solo diálogo con las tres acciones posibles tras generar."""
        dlg = tk.Toplevel(self)
        dlg.title("Cotización generada")
        dlg.resizable(False, False)
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()  # Modal

        frm = ttk.Frame(dlg, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="PDF guardado en:").pack(anchor="w")
        ttk.Label(frm, text=ruta_pdf, wraplength=460).pack(anchor="w", pady=(0, 10))

        abrir_var = tk.BooleanVar(value=True)
        imprimir_var = tk.BooleanVar(value=False)
        cargar_var = tk.BooleanVar(value=False)

        ttk.Checkbutton(frm, text="Abrir el PDF ahora", variable=abrir_var).pack(anchor="w")
        ttk.Checkbutton(frm, text="Enviar a impresión (impresora predeterminada)",
                        variable=imprimir_var).pack(anchor="w")
        if self.on_pdf_generado:
            ttk.Checkbutton(frm, text="Cargar en la pestaña de Órdenes de Trabajo",
                            variable=cargar_var).pack(anchor="w")

        def aceptar():
            dlg.destroy()
            if abrir_var.get():
                cotejo_core.abrir_pdf(ruta_pdf)
            if imprimir_var.get():
                if not cotejo_core.imprimir_pdf(ruta_pdf):
                    messagebox.showwarning(
                        "Impresión no disponible",
                        "No se pudo enviar directo a la impresora (el visor de PDF\n"
                        "predeterminado no admite impresión automática).\n\n"
                        "Se abrirá el PDF: imprímelo con Ctrl+P.")
                    cotejo_core.abrir_pdf(ruta_pdf)
            if cargar_var.get() and self.on_pdf_generado:
                self.on_pdf_generado(ruta_pdf)

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(14, 0))
        ttk.Button(btns, text="Aceptar", command=aceptar).pack(side="right")
        ttk.Button(btns, text="Cerrar sin acciones", command=dlg.destroy).pack(side="right", padx=(0, 8))

        dlg.bind("<Return>", lambda e: aceptar())
        dlg.wait_window()

    def _abrir_mes(self):
        if self.ultimo_pdf and os.path.exists(self.ultimo_pdf):
            _abrir_carpeta(os.path.dirname(self.ultimo_pdf))
        elif self.ruta_maestra:
            _abrir_carpeta(self.ruta_maestra)
