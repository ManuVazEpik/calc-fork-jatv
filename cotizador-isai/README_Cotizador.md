# 🏛️ Cotizador Notarial CDMX 116 — README

**Versión:** 8.3.4 (22 de diciembre de 2026). Los cambios de cada versión están en la [sección 9](#9-historial-de-cambios).
**Archivo HTML:** `Cotizador_ISAI.html` (antes `Calculos_2026.html`) — Compraventa y Adjudicación en un solo archivo, con pestañas y **tablas por vigencia** (2026 y 2027).
**Envoltorio de escritorio:** `app.py` (pywebview) → `Cotizador_Pro.exe` (PyInstaller).
**Sustituye a:** `Read_Me.txt`, `README_Adjudicacion.md`, `Adjudicacion.html`, `app2.py` y `Cotizador_Adjudicacion.exe`.

> ⚠️ **Por el momento el cotizador no se puede ejecutar desde el `.exe`, solamente desde el `.py`.**
> **v8.3.4 corrige la causa** (al `.exe` le faltaba la carpeta `webview/js` de pywebview; ver la sección 6). Este aviso se quita cuando se compile de nuevo con `Compilar_Actualizacion.bat` en la oficina y su paso *[4/5] Probando el programa compilado* diga *Autoprueba correcta*.
> `Cotizador_Pro.exe` todavía no funciona correctamente, así que no se debe distribuir ni usar en la oficina hasta que se corrija y se quite este aviso. Mientras tanto, el programa se abre con `python app.py`:
>
> ```bat
> pip install pywebview fpdf pypdf "reportlab>=4,<5" pdfplumber
> cd cotizador-isai
> python app.py
> ```
>
> Para revisar una PC: `python app.py --autoprueba` deja el resultado en `Cotizador_autoprueba.json` y el detalle en `Cotizador_registro.log`.

**Propósito:** automatización exacta, matemática y legal, del cálculo de Impuesto sobre Adquisición de Inmuebles (ISAI), Derechos del Registro Público, avalúos, erogaciones, honorarios arancelarios y servicios complementarios bancarios para la Ciudad de México.

---

## 1. Estructura de archivos

| Archivo | Qué es |
|---|---|
| `Cotizador_ISAI.html` | El núcleo. Contiene la interfaz (CSS), el bloque **0. PERFILES** (textos de cada pestaña), el bloque **1. TABLAS POR VIGENCIA** (todas las tablas de cada año, incluidas las anteriores), el motor matemático (`calcular()`), el lector CSV y la impresión a PDF. Se abre directamente en Chrome para pruebas o ediciones. |
| `app.py` | El "puente": script de Python que levanta la ventana de Windows con pywebview y carga el HTML. La constante `HTML` al inicio del archivo es el único lugar donde se nombra el HTML; sirve tanto en modo prueba (`python app.py`) como dentro del `.exe`. También conecta las pestañas Cotejos y Órdenes de trabajo con `../suite-notarial/cotejo_api.py` (ver sección 6). No contiene validación de licencia (ver sección 11). |
| `Cotizador_Pro.exe` | Generado en `dist/Cotizador_Pro/`. Lleva Python, el HTML y los módulos del cotejo empaquetados; se distribuye la carpeta completa. **Editar el HTML sin recompilar no cambia nada en el programa instalado.** **Por ahora no se usa:** ver el aviso al inicio. |
| `respaldo_v7.5/` | Carpeta sugerida para conservar `Calculos_2026.html` v7.5, `Adjudicacion.html`, `app2.py`, `Read_Me.txt` y `README_Adjudicacion.md`. Ya no se usan ni se compilan. |

---

## 2. Pestañas: Compraventa y Adjudicación

Un solo motor con dos **perfiles**. La pestaña activa decide qué reglas de condonación y de avalúo recibe cada operación **en el momento de agregarla a la cola**; la operación guarda su perfil, así que en una misma corrida pueden convivir cotizaciones de compraventa y de adjudicación, cada una calculada con sus reglas.

- Al cambiar de pestaña, el campo *Tipo de Operación* toma el texto por defecto del perfil ("Compraventa, Donacion, Credito, etc." / "Adjudicación") **solo si no se había personalizado**; un texto escrito a mano no se pisa.
- Las filas cargadas desde CSV toman el perfil de la pestaña activa al momento de subir el archivo.
- Todo lo demás es común a ambas pestañas: tablas de ISAI, derechos y honorarios, modo banco, servicios complementarios, avalúo (3 ‰ o GDC 2 ‰), lector CSV, impresión y selección de firmante.

### Tablas por vigencia

Todas las cifras que cambian con el tiempo (ISAI, derechos del RPP, reducciones de la Jornada, tope de avalúo, honorarios) viven en **versiones con fecha de inicio y fin**. Las versiones anteriores **no se borran**: quedan para consultas y para recotizar operaciones de su época.

- Arriba del formulario, **📅 Tablas a aplicar** elige la versión. Al abrir el programa se selecciona sola la que cubre la fecha de hoy. Si ninguna la cubre, toma la más reciente y avisa en rojo que está vencida.
- Cada operación **guarda la versión** con la que se agregó a la cola, igual que guarda su pestaña. Una misma corrida puede mezclar versiones; cada reporte imprime "Tablas aplicadas: …".
- **📚 Consultar tablas** muestra todas las tablas de la versión elegida y, para 2027, los derechos y costos de referencia: certificados, AGN, SEDUVI, predial y agua, apostilla y multas.

| Versión | Vigencia | Contenido | Pendiente |
|---|---|---|---|
| `2026` | 01/01/2026 – 31/12/2026 | Tablas 2026 originales del programa | — |
| `2027-01` | 01/01/2027 – 31/01/2027 | Tarifa ISAI 2027; Jornada Notarial 2027 (art. 275 Bis) con nuevo tramo de 10 %; Programa de Sucesiones 2027 (art. 275 Ter); derechos del RPP "Tabla 1", vigente solo en enero | Honorarios y modo banco siguen con el **Arancel 2026**. Los derechos del RPP cambian el **1 de febrero de 2027** con la nueva UMA: hace falta la "Tabla 2" para crear la versión `2027-02`. |

### Reglas de reducción y avalúo — solo con ⚖️ *Calcular con Jornada Notarial* marcada

**Compraventa (Jornada Notarial)**

| Valor catastral 2026 | Valor catastral 2027 | Reducción de ISAI y Derechos RPP |
|---|---|---|
| Hasta $465,580.00 | Hasta $483,132.00 | 60 % |
| $465,580.01 – $931,158.00 | $483,132.01 – $966,263.00 | 40 % |
| $931,158.01 – $1,396,737.00 | $966,263.01 – $1,449,394.00 | 30 % |
| $1,396,737.01 – $1,706,311.00 | $1,449,394.01 – $1,770,639.00 | 20 % |
| — | $1,770,639.01 – $2,508,403.00 | 10 % (nuevo en 2027) |
| Desde $1,706,311.01 | Desde $2,508,403.01 | Sin reducción |

Avalúo: se pide con catastral **mayor a** $1,396,737.00 (2026) o $1,449,394.00 (2027). El documento 2027 lo llama "avalúo para fines estadísticos" para el tramo de $1,449,394.00 a $1,770,639.00.

**Adjudicación (Programa de Sucesiones)**

| Valor catastral 2026 | Valor catastral 2027 | Reducción |
|---|---|---|
| Hasta $2,417,272.00 | Hasta $2,508,403.00 | 80 % |
| $2,417,272.01 – $2,843,849.00 | $2,508,403.01 – $2,951,062.00 | 40 % |
| Desde $2,843,849.01 | Desde $2,951,062.01 | Sin reducción; se pide avalúo |

Con la casilla de Jornada **desmarcada**, ambas pestañas se comportan igual: sin reducción, base de impuestos = mayor entre operación y catastral, y avalúo siempre (salvo en modo banco, donde depende de *Calcular Avalúo en Banco*).

Fundamento: ISAI art. 113, derechos del RPP art. 196, Jornada Notarial art. 275 Bis y Programa de Sucesiones art. 275 Ter del Código Fiscal de la Ciudad de México. Cada versión anota su fuente en el campo `fuente`, y el programa la muestra bajo el selector.

---

## 3. Cómo funciona el motor (`calcular()`)

1. **Versión y perfil.** `V = TABLAS[c.ver]` es la versión de tablas con la que se agregó la operación, y `P = V.COND[c.perfil]` las reglas de su pestaña en esa versión. Si una operación llegara sin versión válida, el motor falla visiblemente (consola F12) en lugar de calcular con tablas equivocadas.
2. **Base máxima** `max_base = max(operación, catastral)`. Es la base de los honorarios y del avalúo.
3. **Condonación.** Si la Jornada está marcada y el catastral está entre $0.01 y `P.TOPE_CONDONACION`, se busca el tramo en `P.TABLA_COND` y se toma su porcentaje. En ese caso la **base de ISAI y Derechos es el valor catastral**, no la base máxima. (Regla de oro de la Fase 3: con Jornada, el ancla cambia al catastral.)
4. **ISAI** = cuota fija + excedente × tasa, según `TABLA_ISAI` sobre la base del punto 3, menos el porcentaje de condonación.
5. **Derechos del RPP** = cuota fija de `TABLA_DER` sobre la misma base, menos el mismo porcentaje. En **modo banco** se duplican (×2) *después* de la reducción: hay dos actos, el traslativo y el crédito.
6. **Avalúo.** Se calcula si la Jornada está desmarcada, o si está marcada y el catastral rebasa `P.TOPE_SIN_AVALUO`. En modo banco, además, solo si *Calcular Avalúo en Banco* está marcada. Fórmula: `millar × base máxima / 1000`, más 16 % de IVA, más $2,125.00. `millar` es **3** por defecto y **2** con la casilla 📐 *Avalúo GDC* marcada; la casilla no altera cuándo se pide avalúo, solo el factor.
7. **Honorarios.** Sin banco: `TABLA_HON` sobre la base máxima × 1.18. Con banco: `TABLA_CRED` evaluando por separado la operación (tope $105,000.00) y el crédito, ambos × 1.35, sin aplicar el 1.18.
8. **IVA de honorarios** 16 %. **Erogaciones** fijas $16,000.00. **Servicios complementarios bancarios** (solo modo banco): seis rubros fijos por $12,764.00 que se suman al total *después* del IVA, sin inflar la base de honorarios.
9. **Porcentajes de la operación.** Con *% que se adquiere* distinto de 100, el ISAI se calcula según el método elegido. Con *tarifa sobre el valor total × %*, se aplica la tabla a la base completa y el impuesto se multiplica por el %. Con *tarifa sobre el valor de la parte*, se aplica la tabla a `base × %`. En ambos casos la reducción de la Jornada se busca con el catastral **del inmueble completo**. Después, derechos, avalúo, honorarios (antes del IVA) y erogaciones se multiplican por su propio % (100 % por omisión; 0 % = no se cobra). Los servicios complementarios bancarios no cambian.
10. **Totales.** Subtotal erogaciones = ISAI + Derechos + Avalúo + Erogaciones. Total honorarios = Honorarios + IVA + complementarios. Total a pagar = suma de ambos. El PDF indica qué base se usó para impuestos y, cuando aplica, que el avalúo fue a 2 al millar.

---

## 4. Dónde se actualizan las cifras

Todo está en el bloque **`1. TABLAS POR VIGENCIA`** de `Cotizador_ISAI.html`, en la lista `VERSIONES_TABLAS`. Cada versión tiene:

| Campo | Contenido |
|---|---|
| `id`, `nombre` | Identificador interno (`'2027-01'`) y texto que ve el usuario (`'2027 (enero)'`). |
| `desde`, `hasta` | Vigencia en formato `AAAA-MM-DD`. Con ellas se elige la versión del día. |
| `fuente`, `pendientes` | Texto que se muestra bajo el selector: de dónde salen las cifras y qué falta. |
| `ISAI` | `[lím. inferior, lím. superior, cuota fija, factor]` — art. 113. |
| `DER` | `[lím. inferior, lím. superior, cuota]` — derechos del RPP, art. 196. |
| `COND.compraventa`, `COND.adjudicacion` | `TABLA_COND: [desde, hasta, % (0.60 = 60 %)]` y `TOPE_SIN_AVALUO`. `TOPE_CONDONACION` se calcula solo con el último tramo. |
| `HON` | Arancel de honorarios `[inf, sup, cuota fija, factor]`; el motor lo multiplica por 1.18. Hoy ambas versiones usan `HON_2026`. |
| `CRED` | Arancel de operaciones con crédito (modo banco). Hoy ambas versiones usan `CRED_2026`. |
| `OTROS` | Derechos de referencia que solo se consultan: `[dependencia, artículo, concepto, costo]`. |

Siguen fijas en `calcular()` y `on_calc()` las cifras internas de la notaría: erogaciones $16,000.00; avalúo a 3 ‰ (2 ‰ con GDC) + IVA + $2,125.00; factores 1.18 y 1.35; tope de $105,000.00; y servicios complementarios bancarios por $12,764.00. Si cambia un rubro bancario, se edita en **los dos lugares**: la suma del motor y la fila del PDF.

### 4.1 Firmantes del PDF

En `imprimirConFirma()`: nombres de las opciones 1 y 2 y el texto del `prompt`. El nombre por defecto aparece además en el `<span class="firma-dinamica">` de la plantilla del reporte.

---

## 5. Cómo agregar una versión nueva de tablas

**Nunca se edita ni se borra una versión anterior:** se agrega una nueva al final de `VERSIONES_TABLAS`.

1. **Respaldar** `Cotizador_ISAI.html`.
2. Copiar el bloque `{ id: ..., ... }` de la última versión y pegarlo después de ella, separado por una coma.
3. Cambiar `id`, `nombre`, `desde`, `hasta`, `fuente` y `pendientes`. Las fechas no deben encimarse con las de otra versión.
4. Cambiar **solo** las tablas que cambiaron; las demás pueden quedarse igual o apuntar a la misma constante, como `HON: HON_2026`. Ejemplo para febrero de 2027, cuando llegue la Tabla 2 del RPP: copiar `2027-01`, poner `id: '2027-02'`, `desde: '2027-02-01'`, `hasta: '2027-12-31'` y reemplazar solo `DER`.
5. Reglas de captura:
   - Números **sin comas ni signo de pesos** y con **punto decimal**: `2508403.00`, no `$2,508,403.00`.
   - Porcentajes como decimal: `0.80` = 80 %, `0.10` = 10 %.
   - El `desde` de cada tramo es el centavo siguiente al `hasta` del anterior.
   - El último límite superior de ISAI y DER es `Infinity`.
6. Actualizar la versión del programa en el `<title>` y el `<h2>`, y el historial de este README.
7. **Guardar** en UTF-8.
8. **Probar** en el navegador: el selector debe mostrar la versión nueva con sus fechas, y *📚 Consultar tablas* debe mostrar las cifras capturadas. Además, con los casos de la sección 8:
   - un catastral igual al `hasta` de un tramo recibe ese porcentaje, y un centavo más recibe el siguiente;
   - un catastral igual a `TOPE_SIN_AVALUO` muestra avalúo `$0.00`, y un centavo más muestra el avalúo calculado.
9. **Recompilar el `.exe`** (sección 6).

Si la página sale en blanco o *Generar Reportes* no hace nada, casi siempre falta o sobra una coma o un corchete en `VERSIONES_TABLAS`. La consola del navegador (F12 → *Console*) señala la línea exacta.

---

## 6. Compilar el `.exe`

> ⚠️ **Por ahora el `.exe` no se usa:** el cotizador solo se ejecuta desde el `.py` (`python app.py`). Esta sección queda para cuando se corrija el `.exe`.

Un solo programa: `Cotizador_Pro.exe`, con una sola ventana y cuatro pestañas arriba: 🏛️ *Cotizador ISAI*, 📑 *Cotejos*, 📋 *Órdenes de trabajo* (la antigua Suite Notarial de `../suite-notarial`) y 🌐 *SRE*. El `.spec` incrusta también la plantilla `../sre/SRE-2022-084-006-A_plantilla.pdf`.

1. Doble clic en `cotizador-isai\Compilar_Actualizacion.bat`. Revisa que Python sea 3.9 o más nuevo (se recomienda 3.12), instala las dependencias (`pyinstaller pywebview fpdf pypdf "reportlab>=4,<5" pdfplumber`; reportlab se fija en la serie 4 porque la 5.1.0 se instala en Python 3.9 pero no abre), compila `Cotizador_Pro.spec` y copia `Membrete.pdf` y `Dias_Inhabiles.txt` de `..\suite-notarial` junto al `.exe`.
2. Alternativa manual, desde `cotizador-isai`:
   ```cmd
   pyinstaller --clean --noconfirm Cotizador_Pro.spec
   ```
   y luego copiar a mano `..\suite-notarial\Membrete.pdf` y `..\suite-notarial\Dias_Inhabiles.txt` a `dist\Cotizador_Pro\`.
3. El programa queda en la **carpeta** `dist\Cotizador_Pro\` (modo carpeta, ya no un solo archivo): el cotejo necesita sus archivos editables junto al `.exe`. Se distribuye la carpeta completa.
4. **Verificar antes de distribuir:** abrir el `.exe`, confirmar que el encabezado dice **v8.3**, que el selector *📅 Tablas a aplicar* muestra la versión del día, que aparecen las dos pestañas y la casilla *Avalúo GDC*, reproducir un caso de cada tabla de la sección 8; en la pestaña 📑 *Cotejos* generar una cotización de prueba y pasarla a 📋 *Órdenes de trabajo*, y en 🌐 *SRE* generar un formato de prueba.

**Regla de nombres (los tres deben coincidir letra por letra; Windows ignora mayúsculas pero no acentos):**

| Dónde | Valor |
|---|---|
| Nombre del archivo en disco | `Cotizador_ISAI.html` |
| Entrada `datas` de `Cotizador_Pro.spec` | `Cotizador_ISAI.html` |
| Constante `HTML` al inicio de `app.py` | `'Cotizador_ISAI.html'` |

Si el nombre del HTML cambia algún día, se cambia en esos tres lugares y en nada más.

**Por qué el `.exe` no se conectaba con Python (corregido en v8.3.4).** pywebview arma el objeto `window.pywebview` de la página con los archivos de su carpeta `webview/js`. Con algunas combinaciones de PyInstaller y `pyinstaller-hooks-contrib` (por ejemplo PyInstaller 6.9 con hooks-contrib 2024.8) esa carpeta no se metía al `.exe`: compilaba sin error, pero `Cotizador_registro.log` decía `Cannot find JS directory … webview/js` y las pestañas mostraban "solo funcionan dentro del programa de escritorio". Con `python app.py` sí funcionaba porque ahí los archivos están en su lugar. Ahora:
- `Cotizador_Pro.spec` incluye `webview/js` siempre, con cualquier versión;
- `Compilar_Actualizacion.bat` actualiza PyInstaller, hooks-contrib y pywebview, y al final prueba solo el `.exe` (`--autoprueba`);
- la página ya no depende de `window.pywebview`: `app.py` la abre desde su propio servidor local (`suite-notarial/puente_http.py`, solo en 127.0.0.1 y con una clave al azar por cada apertura) y las pestañas llaman a Python por ahí. pywebview queda solo para la ventana y los diálogos de Windows.

**Si una pestaña dice que no hay conexión con Python.** El `.exe` escribe cada vez que se abre el archivo `Cotizador_registro.log` junto a `Cotizador_Pro.exe`: versión de Python y de pywebview, las funciones que se pasaron a la página y cualquier error. `Cotizador_Pro.exe --debug` (o `python app.py --debug`) además permite abrir las herramientas de desarrollador con clic derecho → *Inspeccionar*. Las pestañas esperan hasta 15 s a que llegue la conexión antes de mostrar el aviso, que distingue entre "abierto en el navegador" y "programa abierto sin conexión". `Cotizador_Pro.exe --autoprueba` abre la ventana, comprueba sola la conexión y un cálculo, deja el resultado en `Cotizador_autoprueba.json` y se cierra (ver [`pruebas/LEEME.md`](../pruebas/LEEME.md)).

**Cómo se conectan las pestañas de cotejo.** El cotizador de ISAI es solo JavaScript. Las pestañas Cotejos y Órdenes de trabajo, en cambio, guardan PDF y leen archivos, así que llaman a Python con `window.pywebview.api.<método>()`. La clase `Api` de `app.py` hereda de `CotejoApi` (`../suite-notarial/cotejo_api.py`) y le pasa los diálogos nativos de pywebview para elegir carpetas y PDF. `cotejo_api.py` no hace cálculos propios: usa `cotejo_core.py` (tarifas, impuestos, PDF de cotización) y `ot_core.py` (lectura del PDF, días hábiles, PDF de la orden). Abierto en Chrome no hay pywebview, y esas dos pestañas solo muestran un aviso.

Para probar sin compilar: `python app.py` abre la ventana leyendo `Cotizador_ISAI.html` de esta carpeta y los módulos de `../suite-notarial`.

---

## 7. Manual de usuario

**A. Captura manual**

1. Elegir la pestaña: 🏠 **Compraventa** o 📜 **Adjudicación**, y revisar en **📅 Tablas a aplicar** que la versión corresponda a la fecha de firma. Por omisión es la del día.
2. Llenar Inmueble/Proyecto, Destinatario y Tipo de Operación (se propone un texto según la pestaña; se puede cambiar).
3. Ingresar Valor de Operación y Valor Catastral (la operación no puede ser menor al catastral).
4. Configurar las casillas: ⚖️ Jornada Notarial, 🏦 Modo Banco (pide el importe del crédito y, opcionalmente, *Calcular Avalúo en Banco*) y 📐 **Avalúo GDC** (avalúo a 2 al millar en vez de 3).
5. Clic en **➕ Agregar Cálculo**. Se puede repetir con otra pestaña o configuración: cada operación conserva la suya.
6. Clic en **🚀 Generar Reportes**.

**B. Carga masiva (CSV)**

1. Hacer un Excel con columnas `operacion`, `catastral` (obligatorias) y, opcionales, `jornada` (SI/NO; por defecto SI), `banco` (SI/NO), `credito`, `avaluo` (SI/NO: avalúo en banco) y `gdc` (SI/NO: avalúo a 2 al millar). Se aceptan `S`, `SI`, `1`, `TRUE`, `Y`; cualquier otro valor cuenta como NO.
2. Guardarlo como `.csv` (delimitado por comas o punto y coma) y subirlo con **📁 Subir desde Excel**. Todas las filas toman la pestaña y la versión de tablas activas; cada fila es una operación suelta al 100 % (los porcentajes y las cadenas se capturan a mano).

**C. Exportación a PDF**

Con los reportes generados, pulsar el botón rojo **🖨️ Imprimir PDF**. Un cuadro pregunta quién firma (`1` = Lic. Jaime Alberto Tovar, `2` = Lic. Laura Detoscano Flores; Enter = 1; Cancelar aborta). Las reglas CSS `@media print` ocultan la interfaz y producen un documento corporativo por cotización, listo para imprimir o guardar como PDF desde el diálogo del navegador.

**D. Porcentajes, adquirentes y cadenas de operaciones**

En el recuadro morado **📊 Porcentajes de esta operación**:

1. **% que se adquiere** (100 % por omisión). Los valores de operación y catastral se capturan siempre **del inmueble completo**.
2. **ISAI cuando se adquiere una parte:** *tarifa sobre el valor total × % adquirido*, o *tarifa sobre el valor de la parte adquirida*. Como la tabla es progresiva, la segunda da un ISAI menor.
3. **% que se cobra de cada concepto:** derechos del RPP, avalúo, honorarios y erogaciones, cada uno de 0 a 100 %. *Usar el % adquirido en todos los conceptos* los iguala al % adquirido de un clic, y *Regresar todo a 100%* los reinicia.
4. **👥 Adquirentes** (opcional): nombre y % de cada uno; deben sumar 100 %. El reporte reparte el total de la operación entre ellos; el último absorbe el centavo de redondeo para que la suma sea exacta.
5. **🔗 Encadenar con la operación anterior:** marque esta casilla al agregar una operación que ocurre sobre el **mismo inmueble** que la anterior. Por ejemplo, una adjudicación del 50 % y después la compraventa del 100 %, que suman 150 % de ISAI. Las operaciones encadenadas salen en **un solo reporte**: una sección por operación, el total de cada una y un *Total general*. En las operaciones siguientes ponga en 0 % los conceptos que no se vuelven a cobrar, como el avalúo o las erogaciones.

Al agregar una operación se conservan los valores del inmueble, para encadenar otra sin volver a escribirlos. Los porcentajes, los adquirentes y la casilla de encadenar se reinician. La tabla **Operaciones en la cola** muestra todo lo agregado, con 🔗 en las encadenadas, y permite **Quitar** cualquiera.

**E. Limpiar Memoria** vacía la cola y los reportes.

**F. Cotejos y órdenes de trabajo** (solo en el programa de escritorio)

1. La primera vez que se entra a 📑 *Cotejos* o 📋 *Órdenes de trabajo* se pide el **nombre completo** de quien elabora; aparece en los PDF y en el nombre de los archivos. *Cambiar* lo corrige.
2. Cada pestaña tiene su carpeta maestra: *Usar Escritorio\Cotizaciones* (o *Escritorio\Órdenes de trabajo*) o *Cambiar carpeta…* para elegir otra. Los PDF se guardan en subcarpetas por mes; *📂 Abrir carpeta del mes* la abre.
3. **Cotejos:** marcar *Persona Moral* si aplican retenciones, escribir el descuento (0–100 %, sobre honorarios antes de IVA) y las unidades de desempaste. Agregar cada documento (COTEJO: páginas y tantos; EXPEDICIÓN: páginas y testimonios). El desglose con totales se actualiza solo; ✕ quita un renglón. *📄 Generar cotización (PDF)* crea el PDF y ofrece *Abrir*, *Imprimir*, *📋 Pasar a Órdenes de trabajo* y *Nueva cotización*.
4. **Órdenes de trabajo:** los PDF llegan desde *Pasar a Órdenes de trabajo* o con *📎 Seleccionar PDF(s) de cotización…*. Por cada uno: compareciente, titular/otorgante, detalle, factura con RFC (obligatorio si se marca factura) y un descuento opcional sobre la cotización ya emitida. Opciones: *Tratar EXPEDICIÓN como REEXPEDICIÓN* e *Imprimir al finalizar*. *📋 Generar órdenes* crea los PDF membretados con fecha de entrega a 3 días hábiles; *🖨️ Imprimir últimas generadas* los vuelve a mandar a la impresora.

**G. Formato SRE — Convenio de renuncia (SRE-2022-084-006-A)** (solo en el programa de escritorio)

1. La primera vez: elegir la carpeta (*Usar Escritorio\Formatos SRE* o *Cambiar carpeta…*). Los PDF se guardan por mes.
2. Llenar las secciones como en el formato: encabezado (la fecha de solicitud es la de hoy por omisión), I. datos generales, II. domicilio para notificaciones y personas autorizadas, III. inmueble, IV. forma de adquisición y porcentaje (*✍️ Escribir abajo* arma, por ejemplo, "Compraventa 50% (cincuenta por ciento)"), V. medidas y colindancias, y el anexo si hace falta.
3. *💾 Guardar lugar, domicilio y autorizados como predeterminados*: quedan guardados en esa computadora y se llenan solos en cada formato nuevo.
4. *📄 Generar formato SRE (PDF)* revisa los campos obligatorios y que cada texto quepa en su recuadro; si algo falla, lo lista arriba del botón. Al generar ofrece *Abrir*, *Imprimir* y *Abrir carpeta*.
5. Cada formato guarda también su captura (`_capturas/`): *📂 Cargar captura anterior…* la recupera para corregir y generar un PDF nuevo.
6. Opciones: escribir en MAYÚSCULAS (por omisión), incluir la hoja del instructivo, y la hoja de anexo solo si tiene datos, siempre o nunca.

---

## 8. Casos de prueba

Estos casos se revisan solos en `pruebas/test_motor_isai.py` (ver [`pruebas/LEEME.md`](../pruebas/LEEME.md)); si se cambia uno aquí, se cambia también allá.

### 8.1 Versión `2026`

Todos con Jornada marcada, sin modo banco y operación igual al catastral, salvo donde se indica. Sirven para comprobar que una actualización no rompió la lógica: tras cambiar cifras los importes cambiarán, pero el **comportamiento** (porcentaje aplicado, avalúo sí/no) debe repetirse en las nuevas fronteras.

**Compraventa**

| Caso | Catastral | Operación | Esperado | ISAI | Derechos RPP | Avalúo | Total a pagar |
|---|---|---|---|---|---|---|---|
| Frontera 60 % | 465,580.00 | 465,580.00 | 60 %, sin avalúo | 6,521.52 | 1,002.00 | 0.00 | 40,095.28 |
| Frontera 40 % | 465,580.01 | 465,580.01 | 40 %, sin avalúo | 9,782.28 | 1,503.00 | 0.00 | 43,857.04 |
| Frontera 30 % | 931,158.01 | 931,158.01 | 30 %, sin avalúo | 27,950.01 | 5,260.50 | 0.00 | 74,670.20 |
| Tope sin avalúo | 1,396,737.00 | 1,396,737.00 | 30 %, sin avalúo | 44,959.01 | 17,568.60 | 0.00 | 113,624.84 |
| Un centavo arriba | 1,396,737.01 | 1,396,737.01 | 20 %, **con avalúo** | 51,381.72 | 20,078.40 | 6,985.64 | 129,542.99 |
| Tope de condonación | 1,706,311.00 | 1,706,311.00 | 20 %, con avalúo | 65,151.14 | 20,078.40 | 8,062.96 | 147,885.62 |
| Un centavo arriba del tope | 1,706,311.01 | 1,706,311.01 | Sin condonación, con avalúo | 81,438.93 | 25,098.00 | 8,062.96 | 169,193.02 |
| Jornada desmarcada | 1,000,000.00 | 3,000,000.00 | Sin condonación, con avalúo | 155,322.32 | 25,098.00 | 12,565.00 | 266,676.68 |

**Adjudicación**

| Caso | Catastral | Operación | Esperado | ISAI | Derechos RPP | Avalúo | Total a pagar |
|---|---|---|---|---|---|---|---|
| Frontera 80 % | 2,417,272.00 | 2,417,272.00 | 80 %, sin avalúo | 24,395.59 | 5,019.60 | 0.00 | 97,722.49 |
| Frontera 40 % | 2,417,272.01 | 2,417,272.01 | 40 %, sin avalúo | 73,186.76 | 15,058.80 | 0.00 | 156,552.86 |
| 40 % con operación mayor | 2,500,000.00 | 3,200,000.00 | 40 % sobre el catastral, sin avalúo | 76,017.05 | 15,058.80 | 0.00 | 166,615.09 |
| Tope de condonación | 2,843,849.00 | 2,843,849.00 | 40 %, sin avalúo | 87,780.81 | 15,058.80 | 0.00 | 175,088.23 |
| Un centavo arriba del tope | 2,843,849.01 | 2,843,849.01 | Sin condonación, con avalúo | 146,301.35 | 25,098.00 | 12,021.59 | 255,669.56 |
| Jornada desmarcada | 1,000,000.00 | 3,000,000.00 | Sin condonación, con avalúo | 155,322.32 | 25,098.00 | 12,565.00 | 266,676.68 |
| Modo banco, crédito 1,500,000, sin avalúo banco | 2,000,000.00 | 3,000,000.00 | 80 % sobre el catastral; derechos ×2 | 19,637.02 | 10,039.20 | 0.00 | 106,907.92 |

Los casos "Jornada desmarcada" dan **exactamente lo mismo** en las dos pestañas: es la forma rápida de confirmar que el motor compartido sigue intacto.

**Avalúo GDC (2 al millar)**

| Caso | Pestaña | Catastral | Operación | Avalúo 3 ‰ | Avalúo GDC | Total 3 ‰ | Total GDC |
|---|---|---|---|---|---|---|---|
| Jornada desmarcada | Compraventa | 1,000,000.00 | 3,000,000.00 | 12,565.00 | 9,085.00 | 266,676.68 | 263,196.68 |
| Un centavo arriba del tope | Adjudicación | 2,843,849.01 | 2,843,849.01 | 12,021.59 | 8,722.73 | 255,669.56 | 252,370.70 |
| Tope de condonación (no hay avalúo) | Adjudicación | 2,843,849.00 | 2,843,849.00 | 0.00 | 0.00 | 175,088.23 | 175,088.23 |

Entre 3 ‰ y GDC solo cambian el avalúo, el subtotal de erogaciones y el total; ISAI, derechos y honorarios no se mueven.

---

### 8.2 Versión `2027-01`

Mismas condiciones: Jornada marcada, sin banco, operación igual al catastral, salvo donde se indica. Calculados con las tablas 2027 del programa. Comprobado a mano: con catastral de $483,132.00, ISAI = ($8,726.74 + ($483,132.00 − $297,572.77) × 0.04876) × 40 % = $7,109.84.

| Pestaña | Catastral | Operación | Esperado | ISAI | Derechos RPP | Avalúo | Total a pagar |
|---|---|---|---|---|---|---|---|
| Compraventa | 483,132.00 | 483,132.00 | 60 %, sin avalúo | 7,109.84 | 1,039.60 | 0.00 | 43,629.87 |
| Compraventa | 483,132.01 | 483,132.01 | 40 %, sin avalúo | 10,664.77 | 1,559.40 | 0.00 | 47,704.60 |
| Compraventa | 966,263.01 | 966,263.01 | 30 %, sin avalúo | 30,335.28 | 5,457.90 | 0.00 | 82,029.24 |
| Compraventa | 1,449,394.00 | 1,449,394.00 | 30 %, sin avalúo | 48,651.74 | 18,230.80 | 0.00 | 118,574.41 |
| Compraventa | 1,449,394.01 | 1,449,394.01 | 20 %, **con avalúo** | 55,601.99 | 20,835.20 | 7,168.89 | 135,297.95 |
| Compraventa | 1,770,639.01 | 1,770,639.01 | 10 % (tramo nuevo), con avalúo | 79,486.05 | 23,439.60 | 8,286.82 | 166,532.03 |
| Compraventa | 2,508,403.00 | 2,508,403.00 | 10 %, con avalúo | 118,774.19 | 23,439.60 | 10,854.24 | 222,217.33 |
| Compraventa | 2,508,403.01 | 2,508,403.01 | Sin reducción, con avalúo | 131,971.32 | 26,044.00 | 10,854.24 | 238,018.86 |
| Compraventa (Jornada desmarcada) | 1,000,000.00 | 3,000,000.00 | Sin reducción, con avalúo | 161,180.72 | 26,044.00 | 12,565.00 | 273,481.08 |
| Adjudicación | 2,508,403.00 | 2,508,403.00 | 80 %, sin avalúo | 26,394.26 | 5,208.80 | 0.00 | 100,752.36 |
| Adjudicación | 2,508,403.01 | 2,508,403.01 | 40 %, sin avalúo | 79,182.79 | 15,626.40 | 0.00 | 163,958.49 |
| Adjudicación | 2,951,062.00 | 2,951,062.00 | 40 %, sin avalúo | 94,898.07 | 15,626.40 | 0.00 | 183,763.67 |
| Adjudicación | 2,951,062.01 | 2,951,062.01 | Sin reducción, con avalúo | 158,163.46 | 26,044.00 | 12,394.70 | 269,841.36 |
| Adjudicación, modo banco, crédito 1,500,000 | 2,000,000.00 | 3,000,000.00 | 80 %; derechos ×2 | 20,377.82 | 10,417.60 | 0.00 | 108,027.12 |

Los honorarios de estos casos usan el Arancel 2026. Al cargar el Arancel 2027 cambiarán los totales, pero no el ISAI ni los derechos.

---

## 9. Historial de cambios

Cada renglón dice qué cambió en esa versión. El más reciente va arriba.

| Fecha | Versión | Cambio |
|---|---|---|
| 2026-12-22 | v8.3.4 | **El `.exe` se conecta con Python.** Causa encontrada: al `.exe` le faltaba `webview/js` de pywebview con algunas versiones de PyInstaller. La receta `.spec` la incluye siempre, el `.bat` actualiza las herramientas y prueba el `.exe` al compilar, y las pestañas llaman a Python por un puente local propio (`puente_http.py`) que no depende de `window.pywebview`. Saltos de línea uniformes (`.gitattributes`). |
| 2026-12-22 | README | **Aviso: solo desde el `.py`.** Por el momento el cotizador no se puede ejecutar desde `Cotizador_Pro.exe`, solamente con `python app.py`. Aviso al inicio de este README y en la sección 6; el programa y las tablas no cambian. |
| 2026-12-21 | v8.3.3 | **Pruebas automáticas** (`pruebas/`): motor ISAI, cotejo, órdenes, SRE, la página completa y el `.exe` con `--autoprueba`; corren en GitHub con cada cambio (Windows con Python 3.9 y 3.12). Corrige el formato SRE con el anexo forzado y vacío (antes fallaba). |
| 2026-12-21 | v8.3.2 | **Diagnóstico del `.exe`.** Registro `Cotizador_registro.log` junto al programa, opción `--debug`, espera de hasta 15 s a la conexión con Python y aviso que distingue navegador de "programa sin conexión". |
| 2026-12-21 | v8.3.1 | **Compilador:** fija `reportlab>=4,<5` y revisa la versión de Python. Con Python 3.9, pip instalaba reportlab 5.1.0, que se declara compatible pero exige 3.10 al abrir (*reportlab requires 3.10+*), y el programa no arrancaba. |
| 2026-12-21 | v8.3 | **Formato SRE.** Nueva pestaña 🌐 *SRE* que llena el convenio de renuncia SRE-2022-084-006-A sobre la plantilla en blanco (`../sre/`), con `suite-notarial/sre_api.py` y `sre_core.py`. Ajuste automático del tamaño de letra, continuación de la sección V en la página 3, hojas de anexo adicionales, validación de campos obligatorios, predeterminados por computadora (lugar, domicilio y autorizados) y capturas guardadas para corregir. |
| 2026-12-18 | v8.2 | **Cotejo dentro de la misma ventana.** Tres pestañas arriba: Cotizador ISAI, Cotejos y Órdenes de trabajo (sustituyen al botón que abría el Cotejador en otra ventana). Nuevo `suite-notarial/cotejo_api.py`, que la página llama vía pywebview y que usa sin cambios `cotejo_core.py` y `ot_core.py`. Se conservan todas las funciones de la versión Tkinter (nombre de usuario, carpetas maestras, descuento, desempaste, vista previa, abrir/imprimir, pasar la cotización a Órdenes, factura/RFC, descuento por orden, reexpedición, imprimir al finalizar). Se retiran `--cotejador` y la interfaz Tkinter (a `archivo/cotejador-tkinter/`). |
| 2026-12-18 | v8.1 | **Porcentajes y cadenas.** Por operación: % que se adquiere con método del ISAI a elección (tarifa sobre el valor total × % o sobre el valor de la parte), % editable por concepto (derechos, avalúo, honorarios, erogaciones; 100 % por omisión) y adquirentes con su % para repartir el total. Casilla *🔗 Encadenar con la operación anterior*: las operaciones sobre el mismo inmueble salen en un solo reporte con total general. Nueva tabla *Operaciones en la cola* con botón *Quitar*. Al agregar se conservan los valores del inmueble. Verificación: con todo al 100 %, los 18 casos 2026 dan resultado idéntico; ISAI de la parte comprobado a mano. |
| 2026-12-18 | v8.0 | **Tablas por vigencia.** `Calculos_2026.html` pasa a llamarse `Cotizador_ISAI.html`. Las tablas se guardan en `VERSIONES_TABLAS` con fechas `desde`/`hasta`: se conserva la versión `2026` y se agrega `2027-01` (tarifa ISAI 2027; Jornada Notarial 2027 con tramo nuevo de 10 % hasta $2,508,403.00; Programa de Sucesiones 2027; derechos RPP Tabla 1 de enero de 2027). Nuevo selector *📅 Tablas a aplicar* (elige solo la del día y avisa si está vencida o es futura), panel *📚 Consultar tablas* con los derechos de referencia 2027, y la versión aplicada se imprime en cada reporte. Verificación: los 18 casos de la sección 8.1 dan resultado idéntico con la versión 2026. |
| 2026-12-17 | app.py | **El cotizador de ISAI pasa a ser el programa principal.** `app.py` tiene dos modos: sin argumentos abre el cotizador (pywebview) y con `--cotejador` abre la Suite de cotejos y órdenes (Tkinter); el botón *Cotejos y Órdenes de Trabajo* del HTML relanza el mismo programa en un proceso aparte. Un solo `Cotizador_Pro.spec` en modo carpeta y un solo `Compilar_Actualizacion.bat`; se retira `SuiteNotarial.spec`. (`--cotejador` se retiró después, en v8.2.) |
| 2026-12-17 | Repositorio | **Carpetas por programa.** `cotizador-isai/` (cotizador y su manual), `suite-notarial/` (cotejo, recursos y compilador) y `archivo/` (respaldo v7.5 y manual anterior de cotejos). Se dejan de subir `config_ruta.txt` y `OT_config.txt` (rutas de otra PC), `build/`, `dist/` y `__pycache__/`. `Compilar_Actualizacion.bat` trabaja siempre desde su propia carpeta. |
| 2026-10-30 | v7.6 | **Unificación.** `Calculos_2026.html` y `Adjudicacion.html` se funden en un solo archivo con pestañas 🏠 Compraventa / 📜 Adjudicación. Las reglas de cada trámite viven en el bloque `0. PERFILES` (`TABLA_COND`, `TOPE_SIN_AVALUO`, `tipoDefault`; `TOPE_CONDONACION` derivado); los valores fijos del cotizador base (`1706311.00`, `1396737.00`) pasan al perfil `compraventa`. Cada operación guarda su perfil al entrar a la cola, por lo que una corrida puede mezclar trámites. Verificación: 1,632 combinaciones de entrada (ambos perfiles × jornada × banco × avalúo banco × GDC) dan resultado idéntico a los dos archivos v7.5. Retirados: `Adjudicacion.html`, `app2.py`, `Cotizador_Adjudicacion.exe`, `Read_Me.txt`, `README_Adjudicacion.md` (este README los sustituye). |
| 2026-10-30 | v7.6 | **Avalúo GDC.** Casilla 📐 *Avalúo GDC (2 al millar)*: el avalúo se calcula a 2 ‰ en lugar de 3 ‰; el resto de la lógica (cuándo se pide, IVA, $2,125.00, gating en banco) no cambia. La bandera se guarda por operación; columna opcional `gdc` en el CSV (se detecta antes que `avaluo`, para que un encabezado "Avaluo GDC" no active el avalúo en banco); la fila del PDF se marca "(GDC, 2 al millar)" cuando aplica. Verificación: 336 combinaciones sin GDC idénticas a v7.5. |
| 2026-10-30 | app.py | Unificado a partir de `app2.py`: constante `HTML = 'Calculos_2026.html'`; corregido el modo prueba (el `app.py` anterior buscaba `Calculadora_CDMX_Pro.html` y solo funcionaba compilado); título de ventana "Cotizador Notarial CDMX - Notaría 116". `app2.py` retirado. Confirmado el nombre de la segunda firmante: "LIC. LAURA DETOSCANO FLORES" (sin inicial), como ya lo imprimía el código. |
| 2026-10-07 | v7.5 — ADJ | `Adjudicacion.html` creado a partir de `Calculos_2026.html`. Nueva `TABLA_COND` (80 % hasta $2,417,272.00; 40 % hasta $2,843,849.00); tope de condonación y tope sin avalúo en constantes `TOPE_CONDONACION` y `TOPE_SIN_AVALUO` ($2,843,849.00); título, encabezado y valor por defecto de *Tipo de Operación* ("Adjudicación") ajustados. Motor, tablas y UI sin otros cambios. |
| 2026-10-07 | app2.py | Nombre del HTML en una sola constante `HTML`; corregida la ruta de modo prueba (antes apuntaba a `Calculadora_CDMX_Pro.html`); título de ventana "Cotizador Adjudicación CDMX - Notaría 116". Compilación con `--add-data "Adjudicacion.html;."` y `--name "Cotizador_Adjudicacion"`. |
| 2026 | v7.5 | Fases 1 a 7 del cotizador base (sección 10). |

---

## 10. Bitácora histórica del cotizador base (Fases 1–7)

Registro de cómo evolucionó el sistema, las pruebas realizadas y los errores críticos detectados en los algoritmos originales.

* **Fase 1: Migración de Arquitectura (De Colab a Web Local)**
  * *Contexto:* El código original dependía de Python (`pandas`, `ipywidgets`) y se ejecutaba en Google Colab o Terminal.
  * *Acción:* Se tradujo el 100 % de la lógica a Vanilla JavaScript y HTML5.
  * *Beneficio:* Eliminación de latencia, cero dependencias de internet/servidores externos y portabilidad total. Se creó un *parser* de CSV nativo capaz de limpiar formatos monetarios complejos (signos `$`, comas, texto) directamente en el navegador.

* **Fase 2: 🚨 FIX CRÍTICO — Bug del Arancel en Python Original**
  * *El Error:* En el código semilla de Python, la matriz `RANGES_HONORARIOS` tenía un error tipográfico grave en el primer rango (`2351733.00` en lugar de `235733.00`). Esto colapsaba la matemática del ciclo `for` acumulativo, arrojando honorarios absurdamente bajos (ej. ~$21,000 en operaciones limpias de 5 millones).
  * *La Solución:* Se corrigió la matriz en JavaScript y se implementó una fórmula directa (`Cuota Fija + (Excedente × Factor)`), garantizando el cobro correcto al centavo según el arancel vigente.

* **Fase 3: 🚨 FIX CRÍTICO — Interpretación Legal de Jornada Notarial**
  * *El Error:* El sistema inicial calculaba el ISAI y los Derechos tomando como ancla el valor comercial más alto (`max(Operación, Catastral)`) y *después* aplicaba el descuento de Jornada. Esto arrojaba impuestos altísimos (ej. $195,315.62 de ISAI) que destruían el subsidio fiscal.
  * *La Solución:* Se reestructuró el motor tributario con la regla de oro: **si aplica Jornada Notarial, el ancla cambia y los impuestos se calculan EXCLUSIVAMENTE sobre el Valor Catastral.** Esto redujo el ISAI correctamente a $39,078.92. Se añadió una etiqueta dinámica en el PDF para transparentar qué base usó el sistema.

* **Fase 4: Integración del "Modo Banco" (Créditos Hipotecarios)**
  * *Acción:* Se unificó el script independiente `banco.py` dentro de la herramienta principal.
  * *Lógica Aplicada:* Al activar Banco, el sistema cambia a la `TABLA_CRED` (multiplicador `1.35x`), topa los honorarios de la compraventa a `$105,000 MXN`, calcula los honorarios por el monto del crédito, apaga el avalúo por defecto y **duplica (×2)** el cobro de Derechos de Registro.

* **Fase 5: Inyección de Servicios Complementarios Bancarios**
  * *Acción:* Se añadieron 6 rubros fijos administrativos exigidos por instituciones de crédito (testimonios, PLD, digitalización, análisis, etc.) sumando `$12,764.00 MXN`.
  * *Lógica Aplicada:* Para evitar inflar los impuestos del cliente, estos gastos se programaron como cobros "flat" que se suman al gran total **después** del cálculo del IVA de los honorarios arancelarios. Solo son visibles si el Modo Banco está activo.

* **Fase 6: Compilación a `.exe` y Módulo Micro-SaaS**
  * *Acción:* Se utilizaron `pywebview` y `pyinstaller` para encapsular el HTML en un ejecutable nativo de Windows (sin barra de navegación web).
  * *Monetización:* Se programó un candado en `app.py` que exige una "License Key" válida antes de permitir el acceso al software. *(Ese candado no está en el `app.py` vigente; ver sección 11.)*

* **Fase 7: Selección Dinámica del Firmante en PDF**
  * *Acción:* Adaptación del menú interactivo de la terminal (1/2) a la interfaz visual de forma nativa.
  * *Lógica Aplicada:* Un cuadro de diálogo (`prompt`) intercepta el clic del botón de impresión y pregunta una sola vez qué notario firmará. Si se ingresa "2", inyecta dinámicamente a la Lic. Laura Detoscano Flores en la etiqueta `<span class="firma-dinamica">` de todos los reportes en la cola; con "1", Enter vacío o cualquier otro valor, inyecta el default "LIC. JAIME ALBERTO TOVAR". Si el usuario cancela la ventana, aborta la generación del archivo.

---

## 11. Licencia y monetización (SaaS License Keys)

**Estado real al 30 de octubre de 2026:** ni el `app.py` v7.6 ni el `app.py` anterior contienen validación de licencia alguna (no existe `validar_licencia_online()` ni la clave `PRO-116-2026`); el programa abre directamente. Lo que sigue es la guía para implementarla, no la descripción de algo que ya funcione. El paquete `requests` del paso 2 de la sección 6 solo hace falta para esta función.

Diseño previsto: `app.py` exigiría la clave `PRO-116-2026` para abrir. Para vender el software de forma recurrente:

1. Crear una cuenta como vendedor en **Gumroad** o **Lemon Squeezy**.
2. Crear el producto (ej. "Licencia Anual Cotizador Notarial CDMX").
3. Activar la función de *License Keys*.
4. Escribir en `app.py` la función `validar_licencia_online()` (lectura de `%APPDATA%/licencia_notarial.json`, `requests.post(...)` a la API de la plataforma) y llamarla antes de `webview.create_window`.
5. Recompilar el `.exe`.

**Estrategia de precios (recomendación comercial):** no cobrar $3 USD mensuales; las pasarelas cobran $0.30 USD + 3 % por transacción y destruyen el margen. **Vender la licencia de forma anual (ej. $36 o $49 USD):** las notarías lo pagan como gasto de oficina, el cobro es por adelantado y la comisión se paga una vez al año. El software verifica en segundo plano (`%APPDATA%/licencia_notarial.json`) que la anualidad siga vigente.
