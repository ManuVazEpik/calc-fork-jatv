# notaria_app.py
# -*- coding: utf-8 -*-
"""
SUITE NOTARIAL 116 - Punto de entrada ÚNICO.
Un solo proceso, una sola ventana, dos pestañas:
  1. Cotizador (antes Cotejo.py, consola) - ahora con Descuento y Desempaste.
  2. Órdenes de Trabajo (antes ot_app.py, ventana independiente).

El inicio de sesión (nombre completo) se pide UNA sola vez y aplica a ambas
pestañas. El ícono de la ventana se toma de icono.ico (empaquetado en el exe).
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# Nitidez HD en Windows para que la app no se vea borrosa
if sys.platform.startswith("win"):
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

import cotizador_tab
import ordenes_tab

VERSION = "5.0"


def resource_path(nombre: str) -> str:
    """
    Ruta de un recurso empaquetado por PyInstaller.
    - Ejecutable (onefile u onedir): sys._MEIPASS apunta a la carpeta temporal
      o a _internal, donde PyInstaller coloca los 'datas'.
    - Modo desarrollo (.py): carpeta del script.
    """
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre)


class SuiteNotarial(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()

        # Ícono de la ventana (el ícono del .exe se define en el .spec)
        try:
            self.iconbitmap(resource_path("icono.ico"))
        except Exception:
            pass  # En Linux/macOS o si falta el archivo, se ignora sin romper nada

        # ---- Inicio de sesión obligatorio (una sola vez para toda la suite) ----
        usuario = None
        while not usuario:
            usuario = simpledialog.askstring(
                f"Suite Notarial 116 v.{VERSION}",
                "Bienvenido a la Suite Notarial (Cotizador + Órdenes de Trabajo).\n\n"
                "Por favor, ingrese su NOMBRE COMPLETO:",
                parent=self
            )
            if usuario is None:
                sys.exit(0)  # Cancelar o cerrar = salir por seguridad
            usuario = usuario.strip()
            if not usuario:
                messagebox.showwarning(
                    "Dato requerido",
                    "El programa no avanzará hasta que ingrese su nombre."
                )
        self.usuario = usuario

        # ---- Ventana principal ----
        self.deiconify()
        self.title(f"Suite Notarial 116 v.{VERSION} | Usuario: {self.usuario}")
        self.geometry("1280x740")

        style = ttk.Style(self)
        try:
            style.theme_use("vista" if sys.platform.startswith("win") else "clam")
        except tk.TclError:
            pass

        # ---- Pestañas ----
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # Orden de creación: primero Órdenes (para poder pasarle el puente
        # al Cotizador), pero se inserta el Cotizador como primera pestaña.
        self.tab_ordenes = ordenes_tab.OrdenesTab(self.notebook, usuario=self.usuario)
        self.tab_cotizador = cotizador_tab.CotizadorTab(
            self.notebook, usuario=self.usuario,
            on_pdf_generado=self._enviar_a_ordenes
        )

        self.notebook.add(self.tab_cotizador, text="  1. Cotizador  ")
        self.notebook.add(self.tab_ordenes, text="  2. Órdenes de Trabajo  ")

    def _enviar_a_ordenes(self, ruta_pdf: str):
        """Puente Cotizador -> Órdenes: carga el PDF recién generado y cambia de pestaña."""
        self.tab_ordenes.load_pdfs([ruta_pdf], append=True)
        self.notebook.select(self.tab_ordenes)


if __name__ == "__main__":
    app = SuiteNotarial()
    app.mainloop()
