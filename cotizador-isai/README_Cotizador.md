# 🏛️ Cotizador Notarial CDMX 116 — README

**Versión:** 7.6 (30 de octubre de 2026)
**Archivo HTML:** `Calculos_2026.html` — Compraventa y Adjudicación en un solo archivo, con pestañas.
**Envoltorio de escritorio:** `app.py` (pywebview) → `Cotizador_Pro.exe` (PyInstaller).
**Sustituye a:** `Read_Me.txt`, `README_Adjudicacion.md`, `Adjudicacion.html`, `app2.py` y `Cotizador_Adjudicacion.exe`.

**Propósito:** automatización exacta, matemática y legal, del cálculo de Impuesto sobre Adquisición de Inmuebles (ISAI), Derechos del Registro Público, avalúos, erogaciones, honorarios arancelarios y servicios complementarios bancarios para la Ciudad de México.

---

## 1. Estructura de archivos

| Archivo | Qué es |
|---|---|
| `Calculos_2026.html` | El núcleo. Contiene la interfaz (CSS), el bloque **0. PERFILES** (lo único que distingue Compraventa de Adjudicación), las tablas arancelarias compartidas, el motor matemático (`calcular()`), el lector CSV y la impresión a PDF. Se abre directamente en Chrome para pruebas o ediciones. |
| `app.py` | El "puente": script de Python que levanta la ventana de Windows con pywebview y carga el HTML. La constante `HTML` al inicio del archivo es el único lugar donde se nombra el HTML; sirve tanto en modo prueba (`python app.py`) como dentro del `.exe`. También arranca el Cotejador (`--cotejador`, ver sección 6). No contiene validación de licencia (ver sección 11). |
| `Cotizador_Pro.exe` | Generado en `dist/Cotizador_Pro/`. Lleva Python, el HTML y el Cotejador empaquetados; se distribuye la carpeta completa. **Editar el HTML sin recompilar no cambia nada en el programa instalado.** |
| `respaldo_v7.5/` | Carpeta sugerida para conservar `Calculos_2026.html` v7.5, `Adjudicacion.html`, `app2.py`, `Read_Me.txt` y `README_Adjudicacion.md`. Ya no se usan ni se compilan. |

---

## 2. Pestañas: Compraventa y Adjudicación

Un solo motor con dos **perfiles**. La pestaña activa decide qué reglas de condonación y de avalúo recibe cada operación **en el momento de agregarla a la cola**; la operación guarda su perfil, así que en una misma corrida pueden convivir cotizaciones de compraventa y de adjudicación, cada una calculada con sus reglas.

- Al cambiar de pestaña, el campo *Tipo de Operación* toma el texto por defecto del perfil ("Compraventa, Donacion, Credito, etc." / "Adjudicación") **solo si no se había personalizado**; un texto escrito a mano no se pisa.
- Las filas cargadas desde CSV toman el perfil de la pestaña activa al momento de subir el archivo.
- Todo lo demás es común a ambas pestañas: tablas de ISAI, derechos y honorarios, modo banco, servicios complementarios, avalúo (3 ‰ o GDC 2 ‰), lector CSV, impresión y selección de firmante.

### Reglas vigentes (2026) — operan únicamente con ⚖️ *Calcular con Jornada Notarial* marcada

**Compraventa**

| Valor catastral | Reducción de ISAI y Derechos RPP | Avalúo |
|---|---|---|
| Hasta $465,580.00 | 60 % | No se pide |
| $465,580.01 – $931,158.00 | 40 % | No se pide |
| $931,158.01 – $1,396,737.00 | 30 % | No se pide |
| $1,396,737.01 – $1,706,311.00 | 20 % | **Se pide** (el tope sin avalúo es $1,396,737.00, menor que el tope de condonación) |
| Desde $1,706,311.01 | Sin condonación | Se pide |

**Adjudicación**

| Valor catastral | Reducción de ISAI y Derechos RPP | Avalúo |
|---|---|---|
| Hasta $2,417,272.00 | 80 % | No se pide |
| $2,417,272.01 – $2,843,849.00 | 40 % | No se pide |
| Desde $2,843,849.01 | Sin condonación | Se pide |

Con la casilla de Jornada **desmarcada**, ambas pestañas se comportan igual: sin condonación, base de impuestos = mayor entre operación y catastral, y avalúo siempre (salvo en modo banco, donde depende de *Calcular Avalúo en Banco*).

Fundamento legal (anotar el instrumento y su fecha de publicación cada vez que se actualice): ______________________________

---

## 3. Cómo funciona el motor (`calcular()`)

1. **Perfil.** `P = PERFILES[c.perfil]`: las reglas de la pestaña con la que se agregó la operación. Si una operación llegara sin perfil, el motor falla visiblemente (consola F12) en lugar de calcular con reglas equivocadas.
2. **Base máxima** `max_base = max(operación, catastral)`. Es la base de los honorarios y del avalúo.
3. **Condonación.** Si la Jornada está marcada y el catastral está entre $0.01 y `P.TOPE_CONDONACION`, se busca el tramo en `P.TABLA_COND` y se toma su porcentaje. En ese caso la **base de ISAI y Derechos es el valor catastral**, no la base máxima. (Regla de oro de la Fase 3: con Jornada, el ancla cambia al catastral.)
4. **ISAI** = cuota fija + excedente × tasa, según `TABLA_ISAI` sobre la base del punto 3, menos el porcentaje de condonación.
5. **Derechos del RPP** = cuota fija de `TABLA_DER` sobre la misma base, menos el mismo porcentaje. En **modo banco** se duplican (×2) *después* de la reducción: hay dos actos, el traslativo y el crédito.
6. **Avalúo.** Se calcula si la Jornada está desmarcada, o si está marcada y el catastral rebasa `P.TOPE_SIN_AVALUO`. En modo banco, además, solo si *Calcular Avalúo en Banco* está marcada. Fórmula: `millar × base máxima / 1000`, más 16 % de IVA, más $2,125.00. `millar` es **3** por defecto y **2** con la casilla 📐 *Avalúo GDC* marcada; la casilla no altera cuándo se pide avalúo, solo el factor.
7. **Honorarios.** Sin banco: `TABLA_HON` sobre la base máxima × 1.18. Con banco: `TABLA_CRED` evaluando por separado la operación (tope $105,000.00) y el crédito, ambos × 1.35, sin aplicar el 1.18.
8. **IVA de honorarios** 16 %. **Erogaciones** fijas $16,000.00. **Servicios complementarios bancarios** (solo modo banco): seis rubros fijos por $12,764.00 que se suman al total *después* del IVA, sin inflar la base de honorarios.
9. **Totales.** Subtotal erogaciones = ISAI + Derechos + Avalúo + Erogaciones. Total honorarios = Honorarios + IVA + complementarios. Total a pagar = suma de ambos. El PDF indica qué base se usó para impuestos y, cuando aplica, que el avalúo fue a 2 al millar.

---

## 4. Dónde se actualizan las cifras

### 4.1 Bloque `0. PERFILES` — condonación y avalúo por pestaña

Abrir `Calculos_2026.html` en un editor de texto (Bloc de notas, VS Code) y buscar `0. PERFILES`:

```js
const PERFILES = {
    compraventa: {
        tipoDefault: 'Compraventa, Donacion, Credito, etc.',
        TABLA_COND: [[0.01, 465580.00, 0.60], [465580.01, 931158.00, 0.40], [931158.01, 1396737.00, 0.30], [1396737.01, 1706311.00, 0.20]],
        TOPE_SIN_AVALUO: 1396737.00
    },
    adjudicacion: {
        tipoDefault: 'Adjudicación',
        TABLA_COND: [[0.01, 2417272.00, 0.80], [2417272.01, 2843849.00, 0.40]],
        TOPE_SIN_AVALUO: 2843849.00
    }
};
for (const p of Object.values(PERFILES)) p.TOPE_CONDONACION = p.TABLA_COND[p.TABLA_COND.length - 1][1];
```

| Campo | Qué controla | Cómo se edita |
|---|---|---|
| `TABLA_COND` | Tramos de reducción. Cada tramo es `[desde, hasta, porcentaje]`. | Cambiar cifras o agregar/quitar tramos. |
| `TOPE_SIN_AVALUO` | Hasta qué catastral no se pide avalúo (con Jornada marcada). | Cambiar la cifra. Es independiente del tope de condonación: en Compraventa no coinciden. |
| `TOPE_CONDONACION` | Hasta qué catastral aplica la condonación. | **No se edita**: se calcula solo con el `hasta` del último tramo. |
| `tipoDefault` | Texto que aparece en *Tipo de Operación* al elegir la pestaña. | Cambiar el texto entre comillas. |

No hay ninguna otra cifra de condonación o de avalúo en el archivo.

### 4.2 Sección `1. Tablas Arancelarias` — compartidas por las dos pestañas

| Tabla / cifra | Contenido |
|---|---|
| `TABLA_ISAI` | Tarifa del ISAI: límite inferior, superior, cuota fija, tasa sobre el excedente. |
| `TABLA_DER` | Derechos de inscripción en el RPP por rango de valor. |
| `TABLA_HON` | Arancel de honorarios (sin banco), con factor 1.18. |
| `TABLA_CRED` | Honorarios de operación y de crédito en modo banco, con factor 1.35 y tope de $105,000.00. |
| Cifras fijas en `calcular()` | Erogaciones $16,000.00; avalúo (3 al millar, o 2 con GDC; + IVA + $2,125.00). |
| Cifras fijas en `calcular()` y `on_calc()` | Servicios complementarios bancarios: $2,840 + $2,642 + $1,002 + $2,900 + $1,905 + $1,475 = $12,764.00. Si cambia un rubro hay que editarlo en **los dos lugares** (la suma del motor y la fila del PDF). |

### 4.3 Firmantes del PDF

En `imprimirConFirma()`: nombres de las opciones 1 y 2 y el texto del `prompt`. El nombre por defecto aparece además en el `<span class="firma-dinamica">` de la plantilla del reporte.

---

## 5. Actualización anual paso a paso

1. **Respaldar** el archivo actual (p. ej. copiarlo a `respaldo_v7.6/`) antes de tocarlo.
2. Abrir `Calculos_2026.html` en el editor y localizar el bloque `0. PERFILES`.
3. **Editar los tramos** de `TABLA_COND` del perfil que cambió (o de ambos):
   - Números **sin comas ni signo de pesos** y con **punto decimal**: `2843849.00`, no `$2,843,849.00`.
   - El porcentaje va como decimal: `0.80` = 80 %, `0.40` = 40 %, `0.30` = 30 %.
   - El `desde` de cada tramo es el centavo siguiente al `hasta` del tramo anterior (`2417272.00` → `2417272.01`).
   - Los tramos se separan por comas dentro de los corchetes exteriores. Para agregar un tramo (por ejemplo 20 % hasta $3,200,000.00 en Adjudicación):
     `TABLA_COND: [[0.01, 2417272.00, 0.80], [2417272.01, 2843849.00, 0.40], [2843849.01, 3200000.00, 0.20]],`
     `TOPE_CONDONACION` subirá solo a `3200000.00`.
4. **Editar `TOPE_SIN_AVALUO`** del perfil si cambia el tope para pedir avalúo.
5. Si cambiaron el Código Fiscal o el arancel, editar las tablas de la sección `1. Tablas Arancelarias` (una sola vez: ya no hay dos archivos).
6. Actualizar el año/versión en el `<title>`, en el `<h2>` del encabezado y en este README (secciones 2 y 9); anotar el fundamento legal.
7. **Guardar** en UTF-8 (opción por defecto en VS Code; en Bloc de notas revisar *Guardar como → Codificación*).
8. **Probar** abriendo `Calculos_2026.html` en el navegador con los casos de la sección 8, **en las dos pestañas**, y confirmar que:
   - un catastral igual al `hasta` de un tramo recibe ese porcentaje y un centavo más recibe el siguiente;
   - un catastral igual a `TOPE_SIN_AVALUO` muestra avalúo `$0.00` y un centavo más muestra el avalúo calculado;
   - un catastral arriba del último tramo muestra la nota "Comercial max. sin condonación";
   - la casilla *Avalúo GDC* baja el avalúo (2 ‰) sin mover ningún otro renglón.
9. **Recompilar el `.exe`** (sección 6).

Si el navegador muestra la página en blanco o *Generar Reportes* no hace nada, casi siempre falta o sobra una coma o un corchete en `PERFILES`. La consola del navegador (F12 → *Console*) señala la línea exacta.

---

## 6. Compilar el `.exe`

Un solo programa: `Cotizador_Pro.exe`. Desde la unificación incluye también el **Cotejador** (la antigua Suite Notarial de `../suite-notarial`), que se abre con el botón 📑 *Cotejos y Órdenes de Trabajo* del encabezado.

1. Doble clic en `cotizador-isai\Compilar_Actualizacion.bat`. Instala las dependencias (`pyinstaller pywebview fpdf pypdf reportlab pdfplumber`), compila `Cotizador_Pro.spec` y copia `Membrete.pdf` y `Dias_Inhabiles.txt` de `..\suite-notarial` junto al `.exe`.
2. Alternativa manual, desde `cotizador-isai`:
   ```cmd
   pyinstaller --clean --noconfirm Cotizador_Pro.spec
   ```
   y luego copiar a mano `..\suite-notarial\Membrete.pdf` y `..\suite-notarial\Dias_Inhabiles.txt` a `dist\Cotizador_Pro\`.
3. El programa queda en la **carpeta** `dist\Cotizador_Pro\` (modo carpeta, ya no un solo archivo): el Cotejador necesita sus archivos editables junto al `.exe`. Se distribuye la carpeta completa.
4. **Verificar antes de distribuir:** abrir el `.exe`, confirmar que el encabezado dice **v7.6**, que aparecen las dos pestañas y la casilla *Avalúo GDC*, reproducir un caso de cada tabla de la sección 8 y pulsar 📑 *Cotejos y Órdenes de Trabajo* para confirmar que abre el Cotejador.

**Regla de nombres (los tres deben coincidir letra por letra; Windows ignora mayúsculas pero no acentos):**

| Dónde | Valor |
|---|---|
| Nombre del archivo en disco | `Calculos_2026.html` |
| Entrada `datas` de `Cotizador_Pro.spec` | `Calculos_2026.html` |
| Constante `HTML` al inicio de `app.py` | `'Calculos_2026.html'` |

Si el nombre del HTML cambia algún día, se cambia en esos tres lugares y en nada más.

**Cómo se abre el Cotejador.** `app.py` tiene dos modos: sin argumentos abre el cotizador; con `--cotejador` abre la ventana del Cotejador (Tkinter). El botón del HTML llama a `Api.abrir_cotejador()`, que relanza el mismo programa con `--cotejador` en un proceso aparte (pywebview y Tkinter no pueden compartir el hilo principal de un mismo proceso). Si el Cotejador ya está abierto, avisa en vez de abrir otro. Abierto en Chrome, el botón solo muestra un aviso.

Para probar sin compilar: `python app.py` abre el cotizador leyendo `Calculos_2026.html` de esta carpeta, y el botón abre el Cotejador desde `../suite-notarial`. También se puede abrir el Cotejador directo con `python app.py --cotejador`.

---

## 7. Manual de usuario

**A. Captura manual**

1. Elegir la pestaña: 🏠 **Compraventa** o 📜 **Adjudicación**.
2. Llenar Inmueble/Proyecto, Destinatario y Tipo de Operación (se propone un texto según la pestaña; se puede cambiar).
3. Ingresar Valor de Operación y Valor Catastral (la operación no puede ser menor al catastral).
4. Configurar las casillas: ⚖️ Jornada Notarial, 🏦 Modo Banco (pide el importe del crédito y, opcionalmente, *Calcular Avalúo en Banco*) y 📐 **Avalúo GDC** (avalúo a 2 al millar en vez de 3).
5. Clic en **➕ Agregar Cálculo**. Se puede repetir con otra pestaña o configuración: cada operación conserva la suya.
6. Clic en **🚀 Generar Reportes**.

**B. Carga masiva (CSV)**

1. Hacer un Excel con columnas `operacion`, `catastral` (obligatorias) y, opcionales, `jornada` (SI/NO; por defecto SI), `banco` (SI/NO), `credito`, `avaluo` (SI/NO: avalúo en banco) y `gdc` (SI/NO: avalúo a 2 al millar). Se aceptan `S`, `SI`, `1`, `TRUE`, `Y`; cualquier otro valor cuenta como NO.
2. Guardarlo como `.csv` (delimitado por comas o punto y coma) y subirlo con **📁 Subir desde Excel**. Todas las filas toman la pestaña activa.

**C. Exportación a PDF**

Con los reportes generados, pulsar el botón rojo **🖨️ Imprimir PDF**. Un cuadro pregunta quién firma (`1` = Lic. Jaime Alberto Tovar, `2` = Lic. Laura Detoscano Flores; Enter = 1; Cancelar aborta). Las reglas CSS `@media print` ocultan la interfaz y producen un documento corporativo por cotización, listo para imprimir o guardar como PDF desde el diálogo del navegador.

**D. Limpiar Memoria** vacía la cola y los reportes.

---

## 8. Casos de prueba (parámetros 2026)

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

## 9. Historial de cambios

| Fecha | Versión | Cambio |
|---|---|---|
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
