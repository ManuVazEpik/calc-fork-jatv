# Pruebas automáticas

Revisan solas que el programa siga calculando y generando bien después de cada cambio.
Todas corren en carpetas temporales: **no tocan la configuración de la PC, no copian nada
a la unidad de red `N:\` y no abren ni imprimen PDFs.** Los datos de prueba son ficticios.

## Cómo correrlas

**En Windows:** doble clic en `pruebas\Correr_Pruebas.bat`. La primera vez instala lo necesario
(pytest, Playwright y un Chromium para pruebas). La ventana del Cotizador se abre y se cierra
sola durante un momento: es parte de la prueba. Al final dice *TODAS LAS PRUEBAS PASARON* o
qué prueba falló.

**A mano:**

```bat
pip install -r pruebas\requirements-pruebas.txt
python -m playwright install chromium
cd pruebas
python -m pytest -v
```

Para correr solo un grupo: `python -m pytest -v test_sre.py`. Para saltar las que abren
navegador o ventana: `python -m pytest -m "not navegador and not programa"`.

**En GitHub:** cada vez que se sube un cambio corren solas (pestaña *Actions* del repositorio,
flujo *Pruebas*). En Windows además se compila `Cotizador_Pro.exe` y se prueba el `.exe` ya
compilado, con Python 3.9 y 3.12, y también con PyInstaller 6.9 (la versión con la que el `.exe` salía sin conexión). El programa compilado queda para descargar en *Artifacts*.

## Qué revisa cada archivo

| Archivo | Qué prueba |
|---|---|
| `test_motor_isai.py` | El motor `calcular()` de la página: los 18 casos 2026 de la sección 8 del README, los cortes de rango 2027, el % adquirido y qué tablas se eligen según la fecha. |
| `test_cotejo.py` | Tarifas de cotejo y expedición, IVA y retenciones, descuento y desempaste, validaciones y el PDF de cotización. |
| `test_ordenes.py` | Orden de trabajo a partir de un PDF de cotización real: datos en el PDF, descuento, reexpedición, validaciones e impresión. |
| `test_sre.py` | Formato SRE: plantilla limpia, campos obligatorios, mayúsculas, autorizados, anexo en varias hojas, instructivo, capturas `.json` y predeterminados. |
| `test_puente.py` | El puente local entre la página y Python: que responda, que rechace llamadas sin clave, de otro sitio o a funciones privadas, y que las pestañas funcionen sin `window.pywebview`. |
| `test_interfaz.py` | La página como la usa la oficina: se escriben datos y se presionan botones en Cotizador ISAI, Cotejos → Órdenes y SRE, con la API de Python real conectada. |
| `test_programa.py` | La ventana real: `app.py --autoprueba` y, si ya se compiló, `dist\Cotizador_Pro\Cotizador_Pro.exe --autoprueba`. Detecta si la página no logra conectarse con Python dentro del programa y si al `.exe` le falta `webview/js`. |

## `--autoprueba`

`Cotizador_Pro.exe --autoprueba` (o `python app.py --autoprueba`) abre la ventana, espera
a que la página reciba las funciones de Python, hace un cálculo de ISAI y una llamada de la
página a Python, guarda el resultado en `Cotizador_autoprueba.json` junto al programa y se
cierra sola. Sale con código 0 si todo salió bien. Sirve también para revisar una PC en la que
el programa no funciona: el `.json` y `Cotizador_registro.log` dicen qué falló.

## Cuando se cambian tablas o tarifas

Si se actualizan a propósito las tablas, tarifas o el arancel, algunas pruebas fallarán porque
esperan las cifras anteriores. Se corrige actualizando el valor esperado en la prueba
(y en la sección 8 de `cotizador-isai/README_Cotizador.md` si es un caso del README).
Si una prueba falla **sin** haber cambiado cifras, es un error que hay que revisar.

Opcional: `CHROMIUM_RUTA` permite usar un Chrome/Chromium ya instalado y `COTIZADOR_EXE`
indicar otra ruta del `.exe` compilado.
