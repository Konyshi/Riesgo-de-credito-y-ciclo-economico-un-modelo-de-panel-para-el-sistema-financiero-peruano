# Riesgo de crédito y ciclo económico: un modelo de panel para el sistema financiero peruano

Finanzas I (055D) · Escuela Profesional de Economía · Facultad de Economía · UNCP · 2026-II · **Unidad II**

## 1. Datos del trabajo

| Elemento | Detalle |
|---|---|
| Autor | NUÑEZ APOLINARIO FRANZUA KONYSHI |
| Código de matrícula | 2024200511D |
| Tema del temario | N.º 71 (S11): Riesgo de crédito y ciclo económico: un modelo de panel para el sistema financiero peruano |
| Vías de extracción (Unidad II) | Vía 1: API REST de BCRPData · Vía 2: descarga programática de archivos de la SBS |
| Ventana de datos | enero de 2018 a diciembre de 2025 (96 meses) |
| Fecha de corte (`FECHA_CORTE`) | diciembre de 2025 |
| Repositorio | https://github.com/Konyshi/Riesgo-de-credito-y-ciclo-economico-un-modelo-de-panel-para-el-sistema-financiero-peruano |

## 2. Objetivo

Estimar cómo se relaciona la morosidad de las empresas del sistema financiero peruano con el ciclo económico, usando un panel de 35 entidades con observaciones mensuales completas (banca múltiple, empresas financieras, cajas municipales y cajas rurales) y variables macroeconómicas del BCRP. Toda la base se construyó con código propio a partir de fuentes oficiales.

## 3. Fuentes de datos y vías de extracción

### Vía 1 · API REST de BCRPData (no requiere clave)

Endpoint: `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{código}/json/2018-1/2025-12/esp`

| Variable en la base | Código | Serie oficial (nombre que devuelve la API) | Unidad | Frecuencia |
|---|---|---|---|---|
| `pbi_indice_2007` | PN01770AM | Producto bruto interno y demanda interna (índice 2007 = 100) - PBI | Índice, 2007 = 100 | Mensual |
| `tasa_desempleo_lima` | PN38063GM | Empleo Mensual en Lima Metropolitana - Promedio móvil tres meses (porcentaje) - Tasa de Desempleo (%) | % | Mensual |
| `tasa_activa_tamn` | PN07807NM | Tasas de interés activas y pasivas promedio de las empresas bancarias en MN (términos efectivos anuales) - Activas - TAMN | % efectivo anual | Mensual |
| `tc_interbancario_prom` | PN01207PM | Tipo de cambio - promedio del periodo (S/ por US$) - Interbancario - Promedio | S/ por US$ | Mensual |
| `credito_mn_millones` | PN00496MM | Crédito de las sociedades creadoras de depósito al sector privado (fin de periodo) - Crédito MN (millones S/) | millones de S/ | Mensual |
| `credito_me_millones_usd` | PN00499MM | Crédito de las sociedades creadoras de depósito al sector privado (fin de periodo) - Crédito ME (millones US$) | millones de US$ | Mensual |

Salida cruda: `datos_crudos/api_bcrp/` (6 respuestas JSON sin editar) y `datos_crudos/datos_crudos_api_2024200511D.csv` (576 filas = 6 series × 96 meses).

### Vía 2 · SBS, descarga programática (numeral 2.4.3)

El script lee la página de cada boletín, ubica el enlace del cuadro «Créditos Directos según Situación» y descarga con código los archivos `.XLS` mensuales desde su URL oficial, dejándolos intactos. Plantilla de la URL de cada archivo: `https://intranet2.sbs.gob.pe/estadistica/financiera/{año}/{Mes}/{cuadro}-{abrev}{año}.XLS`

| Segmento | Portal del boletín | Cuadro | Archivos |
|---|---|---|---|
| Banca múltiple | `https://www.sbs.gob.pe/app/stats_net/stats/EstadisticaBoletinEstadistico.aspx?p=1` | B-2315 | 96 |
| Empresas financieras | `https://www.sbs.gob.pe/app/stats_net/stats/EstadisticaBoletinEstadistico.aspx?p=2` | B-3219 | 96 |
| Cajas municipales | `https://www.sbs.gob.pe/app/stats_net/stats/EstadisticaBoletinEstadistico.aspx?p=3` | C-1207 | 96 |
| Cajas rurales | `https://www.sbs.gob.pe/app/stats_net/stats/EstadisticaBoletinEstadistico.aspx?p=4` | C-2207 | 96 |

Salida cruda: `datos_crudos/sbs/<segmento>/` (384 archivos originales), `datos_crudos/sbs/manifiesto_descargas_2024200511D.csv` (URL, código HTTP, tamaño y SHA-256 de cada archivo; 384 de 384 en estado OK) y `datos_crudos/datos_crudos_sbs_2024200511D.csv` (4511 filas, tal como vienen en los archivos).

### Cómo citar las fuentes (APA 7.ª edición)

- Banco Central de Reserva del Perú. (2026). *BCRPData: series estadísticas* [Base de datos]. Recuperado el 24 de noviembre de 2026, de https://estadisticas.bcrp.gob.pe/estadisticas/series/
- Superintendencia de Banca, Seguros y AFP. (2026). *Boletín estadístico: Créditos directos según situación* [Base de datos]. Recuperado el 25 de noviembre de 2026, de https://www.sbs.gob.pe/app/stats_net/stats/estadisticaboletinestadistico.aspx?p=1

## 4. Parámetros congelados y fechas de extracción

Todos los scripts declaran la ventana como constantes (`FECHA_INICIO = 2018-01` y `FECHA_CORTE = 2025-12`), no como fechas dinámicas.

**Las marcas de tiempo de `log_ejecucion.txt` están en UTC** (hora de Perú = UTC−5), por eso un mismo momento puede figurar con distinto día en el log y en la hora local.

| Script | Inicio (UTC) | Inicio (hora de Perú) | Fin (UTC) |
|---|---|---|---|
| `01_extraccion_api.py` | 25-11-2026 04:34 | 24-11-2026 23:34 | 25-11-2026 04:34 |
| `02_scraping_web.py` | 26-11-2026 04:47 | 25-11-2026 23:47 | 26-11-2026 04:58 |
| `03_limpieza_datos.py` | 28-11-2026 04:46 | 27-11-2026 23:46 | 28-11-2026 04:46 |
| `04_analisis.py` | 29-11-2026 03:20 | 28-11-2026 22:20 | 29-11-2026 03:20 |

## 5. Orden de ejecución y entorno

Python **3.13.18** y las librerías de `requirements.txt` con versión exacta:

```
beautifulsoup4==4.13.5
linearmodels==7.1
lxml==6.1.3
matplotlib==3.10.0
numpy==2.4.6
openpyxl==3.1.5
pandas==2.2.3
requests==2.32.4
scipy==1.16.3
statsmodels==0.15.0
xlrd==2.0.2
```

Desde la raíz del proyecto (rutas relativas; no hay rutas absolutas):

```bash
pip install -r requirements.txt
python codigo/01_extraccion_api.py     # API BCRPData (6 series)
python codigo/02_scraping_web.py       # descarga de 384 archivos de la SBS (~11 min por la pausa entre solicitudes)
python codigo/03_limpieza_datos.py     # limpieza, homologación, unión por fecha y base procesada
python codigo/04_analisis.py           # tablas y figuras en /salidas
```

- **No se necesita clave de API**: BCRPData es de acceso público. `.env.example` solo declara `CONTACTO_UA`, un correo opcional que el script 01 agrega al User-Agent.
- `python codigo/02_scraping_web.py --demo` descarga solo 3 meses por segmento en la carpeta `demo_en_vivo/` (demostración en vivo; no toca `datos_crudos/`).
- Cada script agrega sus líneas a `log_ejecucion.txt`: fecha y hora, filas descargadas y código HTTP.

## 6. Estructura del repositorio

```
.
├── codigo/                              4 scripts: 01_extraccion_api, 02_scraping_web, 03_limpieza_datos, 04_analisis
├── datos_crudos/
│   ├── api_bcrp/                        6 respuestas JSON de la API, sin editar
│   ├── sbs/
│   │   ├── banca_multiple/         96 archivos .XLS originales
│   │   ├── empresas_financieras/   96 archivos .XLS originales
│   │   ├── cajas_municipales/      96 archivos .XLS originales
│   │   ├── cajas_rurales/          96 archivos .XLS originales
│   │   └── manifiesto_descargas_2024200511D.csv
│   ├── datos_crudos_api_2024200511D.csv
│   └── datos_crudos_sbs_2024200511D.csv
├── datos_procesados/
│   ├── datos_procesados_2024200511D.csv        base final (4127 filas × 26 columnas)
│   ├── homologacion_entidades.csv       nombre original de la SBS → entidad
│   └── hash_sha256_datos_procesados.txt
├── salidas/                             11 tablas (.csv y .tex) y 6 figuras (.pdf y .png)
├── diccionario_variables.md
├── incidencias_fuente.md
├── log_ejecucion.txt
├── requirements.txt
├── .env.example
└── README.md
```

## 7. Verificación de integridad (SHA-256)

Los hashes se cotejan contra los archivos entregados, no contra una reejecución posterior (las fuentes pueden revisar sus series).

| Archivo | SHA-256 |
|---|---|
| `datos_crudos/datos_crudos_api_2024200511D.csv` | `316e5bd784962aaaac824a118d29b055771d06983d3cbe7309b5b2abd17b6c5c` |
| `datos_crudos/datos_crudos_sbs_2024200511D.csv` | `435b582678a90c342e7f05758231cd19d94d2bbb4005b8210f7443f184828721` |
| **`datos_procesados/datos_procesados_2024200511D.csv`** (archivo procesado) | **`ff082ad7e7a81e8289f88d67a4708a5e986b93a6e395a3eae51a8f664d632ce5`** |

Para comprobarlo: `sha256sum datos_procesados/datos_procesados_2024200511D.csv` (Linux/Colab) o `Get-FileHash <archivo> -Algorithm SHA256` (Windows). El hash de cada archivo original de la SBS está en el manifiesto de descargas.

Reproducibilidad comprobada: el consolidado crudo de la SBS dio el mismo SHA-256 en dos ejecuciones independientes, y la base procesada dio el mismo SHA-256 al reejecutar el script 03 en una copia del repositorio.

## 8. Base procesada

La base tiene 4127 filas (entidad-mes) y 26 columnas  con 52 entidades. El **panel balanceado principal** reúne las 35 entidades con los 96 meses (15 de banca múltiple  6 empresas financieras  10 cajas municipales y 4 cajas rurales): 35 × 96 = 3 360 observaciones. Llave de unión entre las dos fuentes: la fecha mensual. La definición  unidad y fuente exacta de cada variable están en `diccionario_variables.md`.

La **morosidad** se calcula como (créditos vencidos + en cobranza judicial) ÷ créditos directos × 100, con los datos de la SBS.

## 9. Decisiones de calidad de datos

Los datos crudos **nunca se editan**. Lo que sigue documenta qué se encontró y cómo se trató (detalle en `incidencias_fuente.md`).

1. **Observación anómala de Financiera Proempresa, 2019-06.** El archivo de la SBS reporta ese mes los créditos vigentes en cero: el total de créditos directos es 30 652.9 miles de S/ frente a unos 377 870.5 miles en los meses vecinos, y la morosidad calculada sube a 73.79 %. El archivo se volvió a descargar y tiene el mismo SHA-256 (`36900497d3d3a649d39cbe9698cc551173fb0cb8f09723aa5784789fde3acc60`). Se conserva en el crudo, se marca y se excluye de las estimaciones.
2. **Dos filas con descuadre interno** en archivos de la SBS: CMAC Sullana (2018-10, la suma de situaciones difiere del total en -3,794 miles de S/) y CMAC Maynas (2020-03, +71 miles). Quedan marcadas con `flag_descuadre_sbs`.
3. **Cambios de nombre homologados** (la SBS los informa en notas al pie de sus archivos): Banco Financiero → Banco Pichincha (Res. SBS N.º 3261-2018, 22-08-2018); BBVA Banco Continental → Banco BBVA Perú (Res. SBS N.º 1286-2019); Banco Azteca del Perú → Alfin Banco S.A. (Res. SBS N.º 3602-2021, 26-11-2021). Banco de Comercio → BANCOM fue un cambio de marca comercial en abril de 2023 sin cambio de razón social, verificado en fuentes externas porque el archivo de la SBS no trae nota. Además se unifican etiquetas como «(con sucursales en el exterior)» y una errata de la SBS («Finaciera TFC»). Tabla completa: `salidas/tablas/tabla10_homologaciones.csv`.
4. **Compartamos Financiera → Compartamos Banco** (Res. SBS N.º 00348-2025, 30-01-2025) es un cambio de régimen de la misma empresa; se mantiene como dos entidades y queda fuera del panel principal.
5. **Entidades fuera del panel principal (17).** Entraron o salieron del mercado durante la ventana (lista en `salidas/tablas/tabla9_entidades_fuera_panel.csv`). El análisis incluye una robustez con todas las entidades con datos.
6. **Datos faltantes:** 70 filas sin razón de morosidad (Amérika Financiera: 58 meses, Bank of China: 12 meses) porque la SBS las publica sin créditos directos. No se imputa ningún dato.
7. **Sin bloqueos técnicos ni sustitución de fuente:** las 6 solicitudes a la API y las 384 descargas de archivos de la SBS respondieron HTTP 200.

## 10. Análisis y salidas (`04_analisis.py`)

Todas las tablas y figuras se regeneran con `codigo/04_analisis.py` a partir de la base procesada; nada se escribe a mano. Decisiones de modelación:

- Variable dependiente: morosidad_pct = (vencidos + cobranza judicial) / créditos directos x 100.
- Muestra principal: panel balanceado (35 entidades), 2019-07 a 2025-12 (78 meses). Empieza en 2019-07 porque el crecimiento interanual del PBI existe desde 2019-01 y el modelo usa su rezago de 6 meses.
- La observación anómala de Financiera Proempresa (2019-06) queda fuera de las estimaciones: el archivo de la SBS reporta ese mes los créditos vigentes en cero (ver incidencias_fuente.md).
- Las variables macro varían solo en el tiempo (iguales para las 35 entidades): por eso no se usan efectos fijos de tiempo y se reportan tres tipos de errores estándar (por entidad, doble agrupación y Driscoll-Kraay).
- La morosidad es muy persistente: además del modelo estático se estima un modelo dinámico (con la morosidad rezagada) y se reporta el efecto de corto plazo y el de largo plazo.
- El script no tiene componentes aleatorios, por lo que no usa semilla.

| Tabla | Contenido |
|---|---|
| `tabla1_descriptivos` | Descriptivos de la morosidad por segmento |
| `tabla2_colinealidad` | Colinealidad (VIF) de las variables macro |
| `tabla3_regresiones` | Regresiones de panel con efectos fijos (modelo estático) |
| `tabla4_errores_estandar` | Modelo (3) con tres tipos de errores estándar |
| `tabla5_robustez` | Robustez, incluido el modelo dinámico |
| `tabla6_pruebas_conjuntas` | Pruebas conjuntas de significancia (Wald) |
| `tabla7_descriptivos_macro` | Descriptivos de las variables explicativas |
| `tabla8_composicion_panel` | Composición del panel por segmento |
| `tabla9_entidades_fuera_panel` | Entidades fuera del panel balanceado |
| `tabla10_homologaciones` | Homologación de nombres de entidades |
| `tabla11_fuentes_variables` | Fuentes y variables (generada desde el diccionario) |

| Figura | Contenido |
|---|---|
| `fig01_tendencia_morosidad_ciclo` | Morosidad por segmento y ciclo económico |
| `fig02_correlacion_cruzada` | Correlación cruzada con rezagos del PBI |
| `fig03_coeficientes_modelo3` | Coeficientes del modelo (3) |
| `fig04_robustez` | Robustez del efecto del ciclo |
| `fig05_tasa_activa_y_morosidad` | Tasa activa y morosidad |
| `fig06_variables_macro_bcrp` | Variables macro del BCRP |

Nota del log: la persistencia estimada de la morosidad es muy alta (ρ = 0.955), por lo que el efecto de largo plazo del modelo dinámico se interpreta con cautela.

## 11. Ética, legalidad y uso de IA

- Solo se extrae información pública. No se recolectan datos personales (Ley N.º 29733).
- Se revisó el `robots.txt` de cada servidor y quedó registrado en el log: el de `www.sbs.gob.pe` permite la ruta de interés; el de `intranet2.sbs.gob.pe` y el de BCRPData devuelven 404 (sin reglas publicadas).
- Los scripts esperan al menos 1,5 segundos entre solicitudes y se identifican con un User-Agent con el código de matrícula y un correo de contacto.
- **Uso de IA:** se empleó IA generativa (Claude, de Anthropic) como asistente para escribir y depurar el código de extracción, limpieza y análisis y para organizar la documentación. El autor ejecutó todos los scripts, verificó los datos contra las fuentes oficiales y los hashes, y puede explicar cada bloque de código. Ningún dato fue inventado, simulado ni escrito a mano: todos provienen de la ejecución de los scripts 01 y 02.

## 12. Limitaciones conocidas

- El desempleo disponible en BCRPData es el de **Lima Metropolitana** (promedio móvil de 3 meses), no el nacional.
- La tasa activa (TAMN) es el promedio de las empresas bancarias en moneda nacional, no una tasa por entidad: varía solo en el tiempo.
- El crecimiento interanual del PBI existe desde 2019-01 (la ventana de la API empieza en 2018-01), por lo que los modelos con rezagos usan datos desde 2019-07.
- En 2020 las medidas de alivio por el Covid-19 (por ejemplo, la suspensión del conteo de días de atraso, según nota de la SBS en sus archivos) afectan la medición de la morosidad; se reportan robusteces que las consideran.
- El panel balanceado excluye a las entidades que entraron o salieron del mercado, lo que puede sesgar los resultados hacia las sobrevivientes; por eso se reporta también la estimación con todas las entidades.
