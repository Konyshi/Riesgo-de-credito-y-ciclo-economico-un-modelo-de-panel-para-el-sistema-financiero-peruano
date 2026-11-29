# Incidencias de las fuentes

Registro según el numeral 2.4.3 de la consigna. Matrícula 2024200511D. Las horas del log están en UTC (hora de Perú = UTC−5).

## 1. Bloqueos técnicos y sustitución de fuente

**Ninguno.** No se solicitó ni se necesitó la sustitución de ninguna fuente; las dos vías (API y descarga programática) funcionaron.

| Verificación | Resultado |
|---|---|
| Solicitudes a la API de BCRPData | 6 de 6 con HTTP 200 |
| Descargas de archivos de la SBS | 384 de 384 con HTTP 200; 384 en estado OK en el manifiesto |
| `robots.txt` de `www.sbs.gob.pe` | HTTP 200; la ruta de interés está permitida para el User-Agent usado |
| `robots.txt` de `intranet2.sbs.gob.pe` y de BCRPData | HTTP 404 (sin reglas publicadas) |
| Pausa entre solicitudes | 1,5 segundos; User-Agent identificable |

## 2. Anomalías en los datos que publican las fuentes

Son defectos de los propios archivos de la SBS, no del código. Los datos crudos no se editan: se conservan, se marcan y se documenta su tratamiento.

| Archivo | Entidad y mes | Qué se observa | Tratamiento | SHA-256 del archivo |
|---|---|---|---|---|
| B-3219-jn2019.XLS | Financiera Proempresa, 2019-06 | Créditos vigentes en cero; total de 30 652.9 miles de S/ (unos 377 870.5 miles en los meses vecinos); morosidad calculada de 73.79 % | Se conserva en el crudo; se marca y se excluye de las estimaciones | `36900497d3d3a649d39cbe9698cc551173fb0cb8f09723aa5784789fde3acc60` |
| C-1207-oc2018.XLS | CMAC Sullana, 2018-10 | La suma de situaciones difiere del total en -3,794 miles de S/ (total 2 339 304.2 miles) | Se marca con `flag_descuadre_sbs`; la morosidad usa el total que reporta la SBS | `c9c58163a496876ba439b9a910119af9d4bdc00bc0fedb20ade7b2d76b5017bd` |
| C-1207-ma2020.XLS | CMAC Maynas, 2020-03 | La suma de situaciones difiere del total en +71 miles de S/ (total 394 626.5 miles) | Igual que la anterior | `be1f7d3a8f507279ccd8c739b9e1b9839ad393a4f42b4223d80065eefee897f3` |

El archivo de Proempresa se volvió a descargar y su SHA-256 es idéntico al del manifiesto, es decir, la SBS sigue publicando exactamente ese contenido.

## 3. Cambios de denominación informados por la SBS

Las notas al pie de los archivos de la SBS informan los cambios de nombre que se homologan en `03_limpieza_datos.py`: Banco Financiero → Banco Pichincha (Res. 3261-2018), BBVA Banco Continental → Banco BBVA Perú (Res. 1286-2019), Banco Azteca del Perú → Alfin Banco S.A. (Res. 3602-2021) y la conversión de Compartamos Financiera en banco (Res. 00348-2025). El cambio de Banco de Comercio a BANCOM (abril de 2023) fue de marca comercial, sin cambio de razón social, y no trae nota en el archivo de la SBS. La tabla completa está en `salidas/tablas/tabla10_homologaciones.csv`.

