# Calculadora Notarial — fork de trabajo

Herramientas de escritorio para la Notaría 116 de la CDMX. Este repositorio es un fork de
`jatovarv/Calculadora-2027-ISAI-CDMX-EDO-MEX-PERMISOS-S.R.E.` y contiene **dos programas independientes**:

| Carpeta | Programa | Qué hace | Tecnología | Manual |
|---|---|---|---|---|
| `cotizador-isai/` | **Cotizador_Pro** v7.6 | Cotiza compraventas y adjudicaciones de inmuebles: ISAI, derechos del RPP, avalúo, honorarios y modo banco (tarifas CDMX 2026). | HTML + JavaScript dentro de una ventana pywebview | [`README_Cotizador.md`](cotizador-isai/README_Cotizador.md) |
| `suite-notarial/` | **Suite Notarial 116** v5.0 | Cotiza cotejos y copias certificadas, y convierte la cotización en una orden de trabajo membretada con fecha de entrega en días hábiles. | Python + Tkinter | [`README_Suite_Notarial.txt`](suite-notarial/README_Suite_Notarial.txt) |
| `archivo/` | — | Versiones anteriores (v7.5) y manuales obsoletos. No se usan ni se compilan. | — | — |

## Cómo abrir cada programa sin compilar

```bat
cd cotizador-isai
pip install pywebview
python app.py
```

```bat
cd suite-notarial
pip install fpdf pypdf reportlab pdfplumber
python notaria_app.py
```

Para probar solo el cotizador de ISAI basta con abrir `cotizador-isai/Calculos_2026.html` en Chrome.

## Cómo compilar los .exe

- **Cotizador_Pro:** desde `cotizador-isai/`, sigue la sección 6 de `README_Cotizador.md`.
- **Suite Notarial:** doble clic en `suite-notarial/Compilar_Actualizacion.bat`. El resultado queda en `suite-notarial/dist/SuiteNotarial/`.

## Archivos que no se suben

`config_ruta.txt` y `OT_config.txt` los crea cada programa la primera vez que se abre, con las carpetas de esa PC.
Por eso están en `.gitignore`, igual que `build/`, `dist/` y `__pycache__/`.
