# Calculadora Notarial — fork de trabajo

Herramientas de escritorio para la Notaría 116 de la CDMX. Este repositorio es un fork de
`jatovarv/Calculadora-2027-ISAI-CDMX-EDO-MEX-PERMISOS-S.R.E.`.

Es **un solo programa, `Cotizador_Pro.exe`**. Abre el cotizador de ISAI y, desde su botón
📑 **Cotejos y Órdenes de Trabajo**, abre el Cotejador en su propia ventana.

| Carpeta | Qué contiene | Tecnología | Manual |
|---|---|---|---|
| `cotizador-isai/` | **Programa principal.** Cotizador de compraventas y adjudicaciones (ISAI, derechos del RPP, avalúo, honorarios, modo banco; tablas CDMX 2026 y 2027 por vigencia), más `app.py` (arranque de los dos modos), el `.spec` y el compilador. | HTML + JavaScript dentro de una ventana pywebview | [`README_Cotizador.md`](cotizador-isai/README_Cotizador.md) |
| `suite-notarial/` | **Cotejador.** Cotiza cotejos y copias certificadas, y convierte la cotización en orden de trabajo membretada. Incluye `Membrete.pdf` y `Dias_Inhabiles.txt`. | Python + Tkinter | [`README_Suite_Notarial.txt`](suite-notarial/README_Suite_Notarial.txt) |
| `archivo/` | Versiones anteriores (v7.5) y manuales obsoletos. No se usan ni se compilan. | — | — |

## Cómo abrirlo sin compilar

```bat
pip install pywebview fpdf pypdf reportlab pdfplumber
cd cotizador-isai
python app.py
```

`python app.py --cotejador` abre directo el Cotejador. Para probar solo el cotizador de ISAI basta con abrir
`cotizador-isai/Cotizador_ISAI.html` en Chrome (ahí el botón del Cotejador solo muestra un aviso).

## Cómo compilar

Doble clic en `cotizador-isai/Compilar_Actualizacion.bat`. El programa queda en la carpeta
`cotizador-isai/dist/Cotizador_Pro/`, ya con `Membrete.pdf` y `Dias_Inhabiles.txt`; se distribuye esa carpeta completa.

## Archivos que no se suben

`config_ruta.txt` y `OT_config.txt` los crea el Cotejador la primera vez que se abre, con las carpetas de esa PC.
Por eso están en `.gitignore`, igual que `build/`, `dist/` y `__pycache__/`.
