# README — Cotizador Notarial CDMX · ADJUDICACIÓN

**Archivo HTML:** `Adjudicacion.html`
**Envoltorio de escritorio:** `app2.py` (pywebview) → se empaqueta como `Cotizador\_Adjudicacion.exe` con PyInstaller.
**Origen:** copia de `Calculos\_2026.html` (cotizador base, probado y funcional, que **no se modifica**).
**Última actualización de parámetros:** 7 de octubre de 2026.

La única diferencia entre ambos HTML es la **lógica de condonaciones y de avalúo**, que vive en un solo bloque al inicio del `<script>` (bloque **0. PARÁMETROS DE CONDONACIÓN — ADJUDICACIÓN**). Todo lo demás —tablas de ISAI, derechos, honorarios, modo banco, lector CSV, impresión y firma— es idéntico al cotizador base.

\---

## 1\. Reglas vigentes (2026)

### Condonación por valor catastral (aplica a ISAI **y** a Derechos del RPP)

|Valor catastral del inmueble|Reducción|
|-|-|
|Hasta $2,417,272.00|80 %|
|De $2,417,272.01 hasta $2,843,849.00|40 %|
|A partir de $2,843,849.01|Sin condonación|

### Avalúo

|Valor catastral del inmueble|Avalúo|
|-|-|
|De $0.01 hasta $2,843,849.00|**No se pide**|
|A partir de $2,843,849.01|Se pide (fórmula del cotizador base)|

Ambas reglas operan únicamente con la casilla **⚖️ Calcular con Jornada Notarial** marcada. Con la casilla desmarcada el archivo se comporta exactamente como el cotizador base: sin condonación, base = mayor entre operación y catastral, y avalúo siempre.

Fundamento legal (anotar aquí el instrumento y su fecha de publicación cada vez que se actualice): \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

\---

## 2\. Dónde se actualiza

Abrir `Adjudicacion.html` con cualquier editor de texto (Bloc de notas, VS Code, Sublime) y buscar `0. PARÁMETROS`. El bloque se ve así:

```js
// Tramos de reducción por VALOR CATASTRAL: \[desde, hasta, % de reducción (0.80 = 80%)].
const TABLA\_COND = \[\[0.01, 2417272.00, 0.80], \[2417272.01, 2843849.00, 0.40]];

// Tope de valor catastral hasta el cual aplica la condonación: se toma del último tramo (no editar a mano).
const TOPE\_CONDONACION = TABLA\_COND\[TABLA\_COND.length - 1]\[1];

// Con la Jornada marcada NO se pide avalúo hasta este valor catastral; se pide a partir del centavo siguiente.
const TOPE\_SIN\_AVALUO = 2843849.00;
```

|Constante|Qué controla|Cómo se edita|
|-|-|-|
|`TABLA\_COND`|Los tramos de reducción. Cada tramo es `\[desde, hasta, porcentaje]`.|Cambiar cifras o agregar/quitar tramos.|
|`TOPE\_CONDONACION`|Hasta qué catastral aplica la condonación.|**No se edita**: se calcula solo con el `hasta` del último tramo.|
|`TOPE\_SIN\_AVALUO`|Hasta qué catastral no se pide avalúo (con Jornada marcada).|Cambiar la cifra. Hoy coincide con el tope de condonación, pero es independiente por si algún año dejan de coincidir.|

No hay ninguna otra cifra de condonación o de avalúo en el archivo; los antiguos valores fijos (`1706311.00` y `1396737.00` del cotizador base) fueron reemplazados por estas constantes.

\---

## 3\. Cómo actualizar paso a paso (cambio anual)

1. **Respaldar** el archivo actual (p. ej. renombrar a `Adjudicacion\_2026.html`) antes de tocarlo.
2. Abrir `Adjudicacion.html` en el editor de texto y localizar el bloque `0. PARÁMETROS`.
3. **Editar los tramos** de `TABLA\_COND` con las cifras nuevas:

   * Números **sin comas ni signo de pesos** y con **punto decimal**: `2843849.00`, no `$2,843,849.00`.
   * El porcentaje va como decimal: `0.80` = 80 %, `0.40` = 40 %, `0.30` = 30 %.
   * El `desde` de cada tramo es el centavo siguiente al `hasta` del tramo anterior (`2417272.00` → `2417272.01`).
   * Los tramos se separan por comas dentro de los corchetes exteriores. Para **agregar un tercer tramo** (por ejemplo 20 % hasta $3,200,000.00):
`const TABLA\_COND = \[\[0.01, 2417272.00, 0.80], \[2417272.01, 2843849.00, 0.40], \[2843849.01, 3200000.00, 0.20]];`
`TOPE\_CONDONACION` subirá solo a `3200000.00`.
4. **Editar `TOPE\_SIN\_AVALUO`** si cambia el tope para pedir avalúo.
5. Si también cambiaron las tarifas del Código Fiscal o el arancel, editar las tablas de la sección `1. Tablas Arancelarias` (ver sección 7 de este README) **en los dos HTML por igual**.
6. Actualizar el año en el `<title>`, en el `<h2>` del encabezado y en la sección 1 de este README; anotar el fundamento legal.
7. **Guardar** el archivo con codificación UTF-8 (opción por defecto en VS Code; en Bloc de notas revisar el menú *Guardar como → Codificación*).
8. **Probar** abriendo `Adjudicacion.html` directamente en el navegador con los casos de la sección 6 y confirmar que:

   * un catastral igual al `hasta` del primer tramo recibe el primer porcentaje;
   * un centavo más recibe el segundo porcentaje;
   * un catastral igual a `TOPE\_SIN\_AVALUO` muestra avalúo `$0.00`, y un centavo más muestra el avalúo calculado;
   * un catastral arriba del último tramo muestra la nota "Comercial max. sin condonación".
9. **Volver a generar el `.exe`** (sección 4). El `.exe` lleva el HTML incrustado: editar el HTML sin recompilar no cambia nada en el programa instalado.

Si el navegador muestra la página en blanco o el botón *Generar Reportes* no hace nada, casi siempre falta o sobra una coma o un corchete en `TABLA\_COND`. Abrir la consola del navegador (F12 → *Console*) muestra la línea exacta del error.

\---

## 4\. Generar el `.exe` (PyInstaller)

Mismo procedimiento que el cotizador base; solo cambian los nombres de archivo.

1. Abrir la terminal (`cmd` o PowerShell) en la carpeta del proyecto y activar el entorno virtual:

```cmd
   .\\.venv\\Scripts\\activate
   ```

2. Asegurarse de tener las dependencias de empaquetado (solo la primera vez o si se creó un entorno nuevo):

```cmd
   pip install pywebview pyinstaller requests
   ```

3. Compilar:

```cmd
   pyinstaller --noconsole --onefile --add-data "Adjudicacion.html;." --name "Cotizador\_Adjudicacion" app2.py
   ```

4. El ejecutable queda en `dist\\Cotizador\_Adjudicacion.exe`.

**Reglas de nombres, las tres deben coincidir letra por letra (Windows ignora mayúsculas, pero no acentos):**

|Dónde|Valor|
|-|-|
|Nombre del archivo en disco|`Adjudicacion.html` (sin acento)|
|`--add-data "…;."` en el comando|`Adjudicacion.html`|
|Constante `HTML` al inicio de `app2.py`|`'Adjudicacion.html'`|

Si el nombre del HTML cambia algún día, se cambia en esos tres lugares y en nada más.

**Por qué `--name "Cotizador\_Adjudicacion"` y no `"Cotizador\_Pro"`:** con el mismo nombre PyInstaller sobrescribiría `dist\\Cotizador\_Pro.exe` (el cotizador base) y su archivo `.spec`. Con nombres distintos los dos programas pueden compilarse desde la misma carpeta sin pisarse.

**Comparación con el comando del cotizador base:**

||Cotizador base|Adjudicación|
|-|-|-|
|HTML incrustado|`Calculos\_2026.html`|`Adjudicacion.html`|
|Script de Python|`app.py`|`app2.py`|
|Nombre del `.exe`|`Cotizador\_Pro`|`Cotizador\_Adjudicacion`|
|Resto del comando|`--noconsole --onefile`|igual|

Para probar sin compilar: `python app2.py` abre la ventana leyendo `Adjudicacion.html` directamente de la carpeta (la versión corregida de `app2.py` usa el mismo nombre en modo prueba y en modo `.exe`; la anterior buscaba `Calculadora\_CDMX\_Pro.html` en modo prueba).

\---

## 5\. Cómo funciona el motor (resumen de `calcular()`)

El orden de cálculo es el mismo del cotizador base; solo cambian los topes.

1. **Base máxima** = mayor entre valor de operación y valor catastral (`max\_base`). Es la base de los honorarios y del avalúo.
2. **Condonación.** Si la Jornada está marcada y el catastral está entre $0.01 y `TOPE\_CONDONACION`, se busca el tramo en `TABLA\_COND` y se toma su porcentaje. En ese caso la **base de ISAI y derechos es el valor catastral**, no la base máxima.
3. **ISAI** = cuota de la tabla del Código Fiscal sobre la base del punto 2, menos el porcentaje de condonación.
4. **Derechos del RPP** = cuota fija de la tabla sobre la misma base, menos el mismo porcentaje. En **modo banco** los derechos se duplican *después* de aplicar la reducción (hay dos actos: adjudicación y crédito).
5. **Avalúo.** Con Jornada marcada se calcula solo si el catastral rebasa `TOPE\_SIN\_AVALUO`; con Jornada desmarcada se calcula siempre. En modo banco, además, solo si la casilla *Calcular Avalúo en Banco* está marcada. Fórmula: 3 al millar de la base máxima, más IVA, más $2,125.00.
6. **Honorarios**, IVA, erogaciones fijas ($16,000.00) y servicios complementarios bancarios: sin cambios respecto al cotizador base.

\---

## 6\. Casos de prueba (valores esperados con los parámetros de 2026)

Todos con Jornada marcada, sin modo banco y con valor de operación igual al catastral, salvo donde se indica. Sirven para comprobar que una actualización no rompió la lógica; tras cambiar cifras, los importes cambiarán pero el **comportamiento** (porcentaje aplicado, avalúo sí/no) debe seguir el mismo patrón en las nuevas fronteras.

|Caso|Catastral|Operación|Esperado|ISAI|Derechos RPP|Avalúo|Total a pagar|
|-|-|-|-|-|-|-|-|
|Frontera 80 %|2,417,272.00|2,417,272.00|80 %, sin avalúo|24,395.59|5,019.60|0.00|97,722.49|
|Frontera 40 %|2,417,272.01|2,417,272.01|40 %, sin avalúo|73,186.76|15,058.80|0.00|156,552.86|
|40 % con operación mayor|2,500,000.00|3,200,000.00|40 % sobre el catastral, sin avalúo|76,017.05|15,058.80|0.00|166,615.09|
|Tope de condonación|2,843,849.00|2,843,849.00|40 %, sin avalúo|87,780.81|15,058.80|0.00|175,088.23|
|Un centavo arriba del tope|2,843,849.01|2,843,849.01|Sin condonación, con avalúo|146,301.35|25,098.00|12,021.59|255,669.56|
|Jornada desmarcada|1,000,000.00|3,000,000.00|Sin condonación, con avalúo (igual al base)|155,322.32|25,098.00|12,565.00|266,676.68|
|Modo banco, crédito 1,500,000, sin avalúo banco|2,000,000.00|3,000,000.00|80 % sobre el catastral; derechos ×2|19,637.02|10,039.20|0.00|106,907.92|

Los casos "Un centavo arriba del tope" y "Jornada desmarcada" deben dar **exactamente lo mismo** en `Calculos\_2026.html`; es la forma rápida de confirmar que el resto del motor sigue intacto.

\---

## 7\. Tablas compartidas con el cotizador base (no son parte de la condonación)

Estas tablas están en la sección `1. Tablas Arancelarias` y son idénticas en ambos archivos. Si el Código Fiscal o el arancel cambian, hay que actualizarlas **en los dos HTML por igual** y recompilar los dos `.exe`:

|Tabla|Contenido|
|-|-|
|`TABLA\_ISAI`|Tarifa del Impuesto sobre Adquisición de Inmuebles (límite inferior, superior, cuota fija, tasa).|
|`TABLA\_DER`|Derechos de inscripción en el RPP por rango de valor.|
|`TABLA\_HON`|Arancel de honorarios (operación sin banco), con factor 1.18.|
|`TABLA\_CRED`|Honorarios de operación y de crédito en modo banco, con factor 1.35 y tope de $105,000.00.|
|Cifras fijas en `calcular()` y `on\_calc()`|Erogaciones $16,000.00; avalúo (3 al millar + IVA + $2,125.00); servicios complementarios bancarios ($2,840 + $2,642 + $1,002 + $2,900 + $1,905 + $1,475).|

\---

## 8\. Historial de cambios

|Fecha|Versión|Cambio|
|-|-|-|
|2026-10-07|v7.5 — ADJ|HTML creado a partir de `Calculos\_2026.html` y renombrado `Adjudicacion.html`. Nueva `TABLA\_COND` (80 % hasta $2,417,272.00; 40 % hasta $2,843,849.00); tope de condonación y tope sin avalúo en constantes `TOPE\_CONDONACION` y `TOPE\_SIN\_AVALUO` ($2,843,849.00); título, encabezado y valor por defecto de *Tipo de Operación* ("Adjudicación") ajustados. Motor, tablas y UI sin otros cambios.|
|2026-10-07|app2.py|Nombre del HTML en una sola constante `HTML`; corregida la ruta de modo prueba (antes apuntaba a `Calculadora\_CDMX\_Pro.html`); título de ventana "Cotizador Adjudicación CDMX - Notaría 116". Comando de compilación con `--add-data "Adjudicacion.html;."` y `--name "Cotizador\_Adjudicacion"`.|



