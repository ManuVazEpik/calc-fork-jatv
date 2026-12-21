# Formato SRE — Convenio de renuncia (Art. 10 A LIE), personas físicas

`SRE-2022-084-006-A_plantilla.pdf` es el formato oficial en blanco (5 páginas):

1. Homoclave, lugar y fecha de solicitud; I. Datos generales; II. Domicilio para notificaciones; personas autorizadas.
2. III. Descripción y ubicación del inmueble; IV. Forma de adquisición y porcentaje; V. Medidas, linderos y colindancias.
3. Continuación de V, convenio y firma.
4. Anexo: superficie, medidas y colindancias (se puede repetir).
5. Instructivo de llenado.

El PDF no tiene campos rellenables. La pestaña 🌐 **SRE** del cotizador escribe los datos sobre la plantilla
en la posición de cada recuadro (`suite-notarial/sre_core.py`, diccionarios `CAMPOS` y `CAJAS`, en puntos desde
la esquina superior de la página). Si la SRE publica un formato nuevo, se reemplaza esta plantilla y se ajustan
esas coordenadas.

- Cada dato de una línea se achica solo hasta 6 pt si no cabe; si ni así cabe, avisa.
- La sección V empieza en la página 2 y sigue en el recuadro de la página 3; si no cabe, pide pasar el detalle al anexo.
- Las colindancias del anexo agregan tantas hojas 4 como hagan falta.
- Opciones: MAYÚSCULAS (por omisión), hoja de anexo (solo si tiene datos / siempre / nunca), hoja del instructivo.
