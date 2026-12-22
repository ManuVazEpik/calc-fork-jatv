# Calculadora Notarial — fork de trabajo

Herramientas de escritorio para la Notaría 116 de la CDMX. Este repositorio es un fork de
`jatovarv/Calculadora-2027-ISAI-CDMX-EDO-MEX-PERMISOS-S.R.E.`.

Es **un solo programa, `Cotizador_Pro.exe`**, con una sola ventana y cuatro pestañas:
🏛️ **Cotizador ISAI**, 📑 **Cotejos**, 📋 **Órdenes de trabajo** y 🌐 **SRE** (llenado del convenio de renuncia SRE-2022-084-006-A).

| Carpeta | Qué contiene | Tecnología | Manual |
|---|---|---|---|
| `cotizador-isai/` | **Programa principal.** Cotizador de compraventas y adjudicaciones (ISAI, derechos del RPP, avalúo, honorarios, modo banco; tablas CDMX 2026 y 2027 por vigencia), más `app.py` (abre la ventana y conecta las pestañas de cotejo con Python), el `.spec` y el compilador. | HTML + JavaScript dentro de una ventana pywebview | [`README_Cotizador.md`](cotizador-isai/README_Cotizador.md) |
| `suite-notarial/` | **Motor del cotejo.** `cotejo_api.py` (lo que llaman las pestañas Cotejos y Órdenes), `puente_http.py` (servidor local por el que la página llama a Python), `cotejo_core.py` (tarifas, impuestos y PDF de cotización) y `ot_core.py` (lectura del PDF, días hábiles y PDF de la orden). Incluye `Membrete.pdf` y `Dias_Inhabiles.txt`. | Python (sin interfaz propia) | [`README_Suite_Notarial.txt`](suite-notarial/README_Suite_Notarial.txt) |
| `sre/` | Plantilla en blanco del formato SRE-2022-084-006-A. La llena `suite-notarial/sre_core.py` (vía `sre_api.py`). | PDF | [`sre/LEEME.md`](sre/LEEME.md) |
| `pruebas/` | **Pruebas automáticas** del motor ISAI, cotejo, órdenes, SRE, la página completa y el `.exe` (`--autoprueba`). Doble clic en `Correr_Pruebas.bat`; en GitHub corren solas con cada cambio. | pytest + Playwright | [`pruebas/LEEME.md`](pruebas/LEEME.md) |
| `archivo/` | Versiones anteriores (v7.5), la interfaz Tkinter anterior del Cotejador (`cotejador-tkinter/`) y manuales obsoletos. No se usan ni se compilan. | — | — |

> ⚠️ **Por el momento el cotizador no se puede ejecutar desde el `.exe`, solamente desde el `.py`** (`python app.py`, como se indica abajo). La v8.3.4 corrige la causa; el aviso se quita cuando el `.exe` recompilado pase su autoprueba en la oficina. Detalles y cambios de cada versión en [`README_Cotizador.md`](cotizador-isai/README_Cotizador.md).

## Cómo abrirlo sin compilar

```bat
pip install pywebview fpdf pypdf "reportlab>=4,<5" pdfplumber
cd cotizador-isai
python app.py
```

Para probar solo el cotizador de ISAI basta con abrir `cotizador-isai/Cotizador_ISAI.html` en Chrome
(ahí las pestañas Cotejos y Órdenes solo muestran un aviso: necesitan el programa de escritorio para guardar PDF).

## Cómo compilar

Doble clic en `cotizador-isai/Compilar_Actualizacion.bat`. El programa queda en la carpeta
`cotizador-isai/dist/Cotizador_Pro/`, ya con `Membrete.pdf` y `Dias_Inhabiles.txt`; se distribuye esa carpeta completa.

## Pruebas automáticas

Doble clic en `pruebas/Correr_Pruebas.bat` (o `python -m pytest -v` dentro de `pruebas/`).
En GitHub corren solas con cada cambio (pestaña *Actions*) y en Windows también compilan y prueban el `.exe`.
Detalles en [`pruebas/LEEME.md`](pruebas/LEEME.md).

## Archivos que no se suben

`config_ruta.txt`, `OT_config.txt` y `SRE_config.txt` se crean al elegir la carpeta de cada pestaña, con las carpetas de esa PC; `SRE_predeterminados.json` guarda el lugar, el domicilio y los autorizados predeterminados del formato SRE.
`Cotizador_registro.log` y `Cotizador_autoprueba.json` los escribe el programa al abrirse.
Por eso están en `.gitignore`, igual que `build/`, `dist/` y `__pycache__/`.
