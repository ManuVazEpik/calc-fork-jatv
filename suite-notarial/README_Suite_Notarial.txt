========================================================================
 AVISO (fork, v8.2 del Cotizador): este programa ya NO tiene ventana propia.
 Los cotejos y las órdenes de trabajo son las pestañas "📑 Cotejos" y
 "📋 Órdenes de trabajo" de la ventana del Cotizador_Pro.exe. Se compila
 desde cotizador-isai\Compilar_Actualizacion.bat (ver
 cotizador-isai\README_Cotizador.md, secciones 6 y 7 F).
 - Donde este manual dice "SuiteNotarial.exe" o "carpeta SuiteNotarial",
   léase "Cotizador_Pro.exe" y "carpeta Cotizador_Pro".
 - El nombre del usuario se pide al entrar por primera vez a cualquiera de
   las dos pestañas (ya no al abrir el programa).
 - Las carpetas maestras se eligen con los botones de cada pestaña.
 - La interfaz Tkinter (notaria_app.py, cotizador_tab.py, ordenes_tab.py)
   se movió a archivo\cotejador-tkinter\. Las tarifas, los cálculos y los
   PDF siguen en cotejo_core.py y ot_core.py, sin cambios: lo que dice
   este manual sobre ellos sigue vigente.
========================================================================
        MANUAL DE USO Y MANTENIMIENTO - SUITE NOTARIAL 116
                          Versión 5.0
   (Cotizador de Cotejos + Generador de Órdenes de Trabajo unificados)
========================================================================

DESCRIPCIÓN GENERAL
-------------------
La Suite Notarial 116 reúne en UN SOLO PROGRAMA (un solo proceso, una sola
ventana con dos pestañas) las dos herramientas que antes eran separadas:

  Pestaña 1. COTIZADOR: calcula cotejos, expediciones y copias, con IVA,
             retenciones (Persona Moral), y genera el PDF de cotización.
  Pestaña 2. ÓRDENES DE TRABAJO: convierte cotizaciones PDF en órdenes
             de trabajo membretadas, con fecha de entrega en días hábiles.

Al generar una cotización, el programa ofrece cargarla de inmediato en la
pestaña de Órdenes con un clic, sin cambiar de programa ni buscar el archivo.

NOVEDADES DE LA VERSIÓN 5.0
---------------------------
1. DESCUENTO (Cotizador): casilla "Aplicar DESCUENTO" + campo de 0 a 100.
   El porcentaje se deduce de los honorarios (subtotal) ANTES de impuestos;
   IVA y retenciones se recalculan sobre el monto ya descontado. El PDF
   indica el porcentaje aplicado.

2. DESEMPASTE DE PROTOCOLO (Cotizador): casilla "DESEMPASTE de protocolo"
   + campo de 0 a 100 unidades. Cada unidad suma $240.00 + IVA a los
   honorarios (3 unidades = $720.00 + IVA). Aparece como renglón propio
   "DESEMPASTE" en la cotización y fluye automáticamente a la orden de
   trabajo. NOTA: el descuento también afecta al desempaste por ser parte
   de los honorarios (configurable en cotejo_core.py si debe eximirse).

3. PROCESO ÚNICO: un solo .exe, un solo inicio de sesión (nombre completo,
   obligatorio, se pide una sola vez para ambas pestañas).

4. ÍCONO INSTITUCIONAL: el archivo .exe y la ventana del programa muestran
   el logo diseñado (icono.ico).

ARCHIVOS DEL SISTEMA (dentro de la carpeta SuiteNotarial)
---------------------------------------------------------
  SuiteNotarial.exe        -> El programa (doble clic). NUNCA lo saques de
                              su carpeta: necesita sus librerías internas.
  Membrete.pdf             -> Plantilla del membrete (editable/reemplazable).
  Dias_Inhabiles.txt       -> Vacaciones y cierres extra (editable).
  config_ruta.txt          -> Carpeta maestra de Cotizaciones (automático).
  OT_config.txt            -> Carpeta maestra de Órdenes (automático).

CÓDIGO FUENTE (solo para mantenimiento)
---------------------------------------
  notaria_app.py     -> Punto de entrada: login, ventana, pestañas, ícono.
  cotizador_tab.py   -> Interfaz de la pestaña Cotizador.
  cotejo_core.py     -> Tarifas, cálculos e impuestos del Cotizador + PDF.
  ordenes_tab.py     -> Interfaz de la pestaña Órdenes de Trabajo.
  ot_core.py         -> Lectura de PDFs, fechas hábiles y PDF de la orden.
  SuiteNotarial.spec -> Receta de compilación (incluye el ícono).
  Compilar_Actualizacion.bat -> Compilador automático de un clic.

========================================================================
INSTRUCCIONES DE USO DIARIO
========================================================================

1. INICIO DE SESIÓN
   - Doble clic en SuiteNotarial.exe (o su acceso directo).
   - Escriba su NOMBRE COMPLETO y presione OK. Es obligatorio; si cancela,
     el programa se cierra por seguridad. Su nombre queda registrado en
     los PDFs y en los nombres de archivo para control interno.

2. PESTAÑA 1: COTIZADOR
   a) Marque "Factura para Persona Moral" si aplican retenciones.
   b) (Opcional) Marque "Aplicar DESCUENTO" y escriba el porcentaje (0-100).
   c) (Opcional) Marque "DESEMPASTE de protocolo" y escriba las unidades.
   d) Capture cada documento: Tipo (COTEJO o EXPEDICIÓN), Páginas y
      Cantidad, y presione "Agregar documento".
   e) "Vista previa de totales" muestra el desglose sin generar nada.
   f) "GENERAR COTIZACIÓN (PDF)" crea el archivo en la carpeta del mes.
   g) Al terminar, el programa pregunta si desea cargar el PDF en la
      pestaña de Órdenes. Con "Sí", cambia de pestaña automáticamente.

3. PESTAÑA 2: ÓRDENES DE TRABAJO
   - Si llegó desde el Cotizador, el PDF ya está cargado. También puede
     usar "Seleccionar PDF(s) de Cotización..." para archivos anteriores.
   - Llene por cada PDF: Compareciente, Titular/Otorgante, Detalle.
     Si marca Factura, el RFC es obligatorio. El "Desc. %" de esta pestaña
     es independiente: recalcula los montos de una cotización YA emitida.
   - "Generar Órdenes" crea los PDFs membretados con fecha de entrega
     calculada a 3 días hábiles (salta fines de semana, festivos de ley
     y las fechas del archivo Dias_Inhabiles.txt).

4. ¿DÓNDE SE GUARDAN LOS ARCHIVOS?
   - Cotizaciones: carpeta maestra "Cotizaciones" (subcarpetas por mes).
   - Órdenes: carpeta maestra "Órdenes de trabajo" (subcarpetas por mes).
   - La primera vez, el programa pregunta dónde crear cada carpeta.
     Recomendado: responder "Sí" para usarlas en el Escritorio.

========================================================================
CALENDARIO: DÍAS INHÁBILES Y VACACIONES
========================================================================
- Los festivos oficiales de la Ley Federal del Trabajo se calculan solos
  todos los años (1 ene, 1er lunes feb, 3er lunes mar, 1 may, 16 sep,
  3er lunes nov, 25 dic). No hay que configurarlos nunca.
- Para vacaciones de la Notaría o cierres extra: abra Dias_Inhabiles.txt
  (junto al .exe) y escriba UNA fecha por renglón en formato DD/MM/AAAA.
  Guarde el archivo; el programa lo lee en tiempo real.

========================================================================
SOLUCIÓN DE PROBLEMAS FRECUENTES
========================================================================

PANTALLA AZUL "Windows protegió su PC" (SmartScreen)
  CAUSA: programa interno sin firma digital comercial.
  SOLUCIÓN: "Más información" -> "Ejecutar de todas formas". Solo ocurre
  la primera vez con cada versión nueva.

"PermissionError" / "No se pudo guardar el PDF"
  CAUSA: tiene abierto un PDF anterior con el mismo nombre.
  SOLUCIÓN: cierre el PDF en su lector y vuelva a generar.

El programa pregunta otra vez las carpetas maestras
  CAUSA: se borró o movió config_ruta.txt / OT_config.txt, o la carpeta
  guardada ya no existe.
  SOLUCIÓN: responda las preguntas de configuración; se guarda de nuevo.

Quiero CAMBIAR una carpeta maestra
  - Cotizaciones: botón "Cambiar carpeta..." en la pestaña 1.
  - Órdenes: botón "Cambiar carpeta maestra..." en la pestaña 2.

"Membrete no encontrado"
  CAUSA: Membrete.pdf no está junto al .exe.
  SOLUCIÓN: copie Membrete.pdf a la carpeta SuiteNotarial. Mientras tanto,
  las órdenes se generan sin membrete (no se pierde información).

El .exe no muestra el ícono nuevo
  CAUSA: caché de íconos de Windows.
  SOLUCIÓN: mueva el .exe de carpeta y regréselo, o reinicie el Explorador.
  El ícono correcto ya está incrustado en el archivo.

La ventana de descuento/desempaste está gris (deshabilitada)
  CAUSA: es el comportamiento normal; el campo se habilita al marcar la
  casilla correspondiente.

========================================================================
MANTENIMIENTO ANUAL (ACTUALIZACIÓN DE PRECIOS)
========================================================================
PASO 1: EDITAR TARIFAS
  1. Abra cotejo_core.py (Bloc de Notas o IDLE).
  2. En la sección "CONFIGURACIÓN Y CONSTANTES" modifique los valores
     (TARIFA_COTEJO_BASE, TARIFA_DESEMPASTE_UNIDAD, etc.).
  3. Guarde el archivo.

PASO 2: RECOMPILAR (UN CLIC)
  1. Doble clic en Compilar_Actualizacion.bat.
  2. El script instala dependencias, compila en modo carpeta con el ícono,
     copia Membrete.pdf y Dias_Inhabiles.txt, y limpia temporales.
  3. Al ver "ÉXITO", la carpeta dist\SuiteNotarial es el programa nuevo.
  4. Reemplace la carpeta vieja en las computadoras de la oficina y pida
     a los usuarios recrear su acceso directo al nuevo .exe.

PASO 2 (ALTERNATIVO, MANUAL):
  pyinstaller --clean --noconfirm SuiteNotarial.spec

CAMBIAR NOMBRES DEL PERSONAL DIRECTIVO
  - Órdenes: en ot_core.py -> EMITIO_FIJO, AUTORIZA_FIJO, NOTARIA_DEFAULT.
  - Cotizaciones: en cotejo_core.py -> función generar_pdf (Emitió/Autoriza).

CAMBIAR EL ÍCONO
  1. Reemplace icono.ico (mismo nombre) junto al código fuente.
  2. Recompile con el .bat. El .spec ya lo incrusta en el .exe y en la ventana.

========================================================================
NOTAS TÉCNICAS PARA EL DESARROLLADOR
========================================================================
- El PDF de cotización es el "contrato" entre las dos pestañas: el parser
  de ot_core.py depende del encabezado "Notaría 116 CDMX | Fecha: ... |
  Régimen: ..." y del formato exacto de la tabla. NO modificar ese layout
  sin actualizar los regex de parse_cotizacion_text().
- El renglón DESEMPASTE usa Páginas=0 y Cantidad=unidades; el parser lo
  lee como cualquier otro concepto sin cambios de código.
- La nota de descuento del Cotizador se imprime en línea PROPIA (no en la
  línea del Régimen) precisamente para no contaminar el regex del parser.
- console=False en el .spec es correcto: la suite es 100% GUI. En el
  antiguo cotejo.spec era un error latente (Cotejo.py usaba input()).

========================================================================
SOPORTE TÉCNICO
========================================================================
Desarrollado para uso interno de la Notaría 116 CDMX.
Última actualización: Julio 2026.
Creador, diseñador e implementador: Jaime Alberto Tovar Villegas

========================================================================
SECCIÓN CONFIDENCIAL - EXCLUSIVA PARA EL ADMINISTRADOR (J.A.T.V.)
  (Borre esta sección antes de compartir el manual con los usuarios)
========================================================================
RESPALDO DE AUDITORÍA EN RED:
Ambos módulos conservan el respaldo silencioso al servidor:
  N:\textos\DOC\PASANTES\LAURA\Jaime A. Tovar\Cotizaciones\Prueba de cotejo
- Cotizaciones: cotejo_core.py -> constante RUTA_RESPALDO_RED. El archivo
  clonado se renombra "Cotizacion[Nombre_Ingresado]_AAAAMMDD_HHMMSS.pdf".
- Órdenes: ot_core.py -> constante NETWORK_BACKUP_DIR.
Ambos usan patrón de falla silenciosa (try/except pass): sin red, sin
disco N:\ mapeado o fuera de la oficina, el programa continúa sin error
y sin avisar nada al usuario.
