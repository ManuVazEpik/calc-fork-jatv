import os
import sys
import webview

def obtener_ruta_html():
    """ Localiza el HTML tanto en pruebas como cuando ya está oculto en el .exe """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller guarda los archivos incrustados en una carpeta temporal llamada _MEIPASS
        return os.path.join(sys._MEIPASS, 'Calculos_2026.html')
    return os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Calculadora_CDMX_Pro.html')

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