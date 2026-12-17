import os
import sys
import webview

# Nombre del HTML que se incrusta en el .exe.
# Debe coincidir EXACTAMENTE (mayúsculas y acentos incluidos) con el nombre del archivo
# en disco y con el que se pasa a PyInstaller en --add-data "Calculos_2026.html;."
# Desde v7.6 este único HTML contiene las pestañas Compraventa y Adjudicación.
HTML = 'Calculos_2026.html'

def obtener_ruta_html():
    """ Localiza el HTML tanto en pruebas como cuando ya está oculto en el .exe """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller guarda los archivos incrustados en una carpeta temporal llamada _MEIPASS
        return os.path.join(sys._MEIPASS, HTML)
    # Ejecución directa con "python app.py": busca el HTML junto a este archivo
    return os.path.join(os.path.abspath(os.path.dirname(__file__)), HTML)

if __name__ == '__main__':
    ruta = obtener_ruta_html()

    # Crea la ventana del programa
    webview.create_window(
        title='Cotizador Notarial CDMX - Notaría 116',
        url=ruta,
        width=1100,
        height=850,
        min_size=(800, 600)
    )

    # Inicia la interfaz
    webview.start()
