# Nombres y apellidos: NUÑEZ APOLINARIO FRANZUA KONYSHI
# Código de matrícula: 2024200511D
# Tema N.º 71: Riesgo de crédito y ciclo económico: un modelo de panel para el sistema financiero peruano
# Fecha de extracción: API BCRPData 2026-11-25 y SBS 2026-11-26 (este script solo lee datos_procesados)
"""
04_analisis.py  (compatible con Google Colab / Jupyter y con terminal)
--------------------
Genera TODAS las tablas y figuras del artículo a partir de datos_procesados/datos_procesados_<matrícula>.csv.
Nada se escribe a mano: cada tabla y figura sale de este script y se guarda en /salidas.

Contenido:
  A. Descriptivos y tendencias (tabla 1; figuras 1, 2, 5 y 6).
  B. Colinealidad de las variables macro (tabla 2).
  C. Modelo de panel con efectos fijos por entidad (tablas 3 y 4; figura 3).
  D. Robustez, incluido el modelo dinámico (tabla 5; figura 4).
  E. Pruebas conjuntas de significancia (tabla 6).
  F. Datos y métodos: descriptivos de variables explicativas (tabla 7), composición del panel (tablas 8 y 9),
     homologación de nombres de entidades (tabla 10) y fuentes y variables (tabla 11, leída del diccionario).

Decisiones de modelación (se declaran en el artículo):
  - Variable dependiente: morosidad_pct = (vencidos + cobranza judicial) / créditos directos x 100.
  - Muestra principal: panel balanceado (35 entidades), 2019-07 a 2025-12 (78 meses). Empieza en 2019-07 porque
    el crecimiento interanual del PBI existe desde 2019-01 y el modelo usa su rezago de 6 meses.
  - La observación anómala de Financiera Proempresa (2019-06) queda fuera de las estimaciones: el archivo de la SBS
    reporta ese mes los créditos vigentes en cero (ver incidencias_fuente.md).
  - Las variables macro varían solo en el tiempo (iguales para las 35 entidades): por eso no se usan efectos fijos
    de tiempo y se reportan tres tipos de errores estándar (por entidad, doble agrupación y Driscoll-Kraay).
  - La morosidad es muy persistente: además del modelo estático se estima un modelo dinámico (con la morosidad
    rezagada) y se reporta el efecto de corto plazo y el de largo plazo.
  - El script no tiene componentes aleatorios, por lo que no usa semilla.

Salidas (rutas relativas a la raíz del proyecto):
  salidas/tablas/*.csv y *.tex      salidas/figuras/*.pdf y *.png      log_ejecucion.txt (se AGREGA)
Uso (desde la raíz del proyecto):  python codigo/04_analisis.py
"""

import hashlib
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")                      # sin pantalla: solo guarda archivos
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import statsmodels
import statsmodels.api as sm
from scipy.stats import chi2
from statsmodels.stats.outliers_influence import variance_inflation_factor
import linearmodels
from linearmodels.panel import PanelOLS

EN_NOTEBOOK = "ipykernel" in sys.modules

# ----------------------------------------------------------------------------
# 1. PARÁMETROS CONGELADOS
# ----------------------------------------------------------------------------
CODIGO_MATRICULA = "2024200511D"
HASH_ESPERADO = "ff082ad7e7a81e8289f88d67a4708a5e986b93a6e395a3eae51a8f664d632ce5"   # el declarado en el README
VENTANA_INI = "2019-07-01"       # primer mes con crecimiento del PBI y sus rezagos de 3 y 6 meses
VENTANA_ALT_INI = "2019-01-01"   # primer mes con crecimiento interanual del PBI (sin rezagos)
FECHA_FIN = "2025-12-01"
COVID_INI, COVID_FIN = "2020-03-01", "2020-12-01"       # meses de medidas de alivio (sombreado y robustez)
ALIVIO_INI, ALIVIO_FIN = "2020-03-01", "2021-12-01"     # periodo de la variable binaria de alivio (robustez)
SIN_COVID_LARGO_FIN = "2022-06-01"                      # robustez: se excluye 2020-03 a 2022-06
BANDA_DK = 6                     # ancho de banda (meses) de Driscoll-Kraay
RHO_ALERTA = 0.95                # si la persistencia estimada supera este valor, el largo plazo es inestable

# Rutas relativas a la raíz del proyecto (nunca rutas absolutas del computador)
try:
    BASE = Path(__file__).resolve().parent.parent
except NameError:                # en un notebook no existe __file__: se usa la carpeta de trabajo
    BASE = Path.cwd()
ENTRADA = BASE / "datos_procesados" / f"datos_procesados_{CODIGO_MATRICULA}.csv"
DIR_SAL = BASE / "salidas"
DIR_TAB = DIR_SAL / "tablas"
DIR_FIG = DIR_SAL / "figuras"
ARCHIVO_LOG = BASE / "log_ejecucion.txt"
RUTA_DICC = BASE / "diccionario_variables.md"

SEGMENTOS = ["banca_multiple", "empresas_financieras", "cajas_municipales", "cajas_rurales"]
NOMBRES_SEG = {"banca_multiple": "Banca múltiple", "empresas_financieras": "Empresas financieras",
               "cajas_municipales": "Cajas municipales", "cajas_rurales": "Cajas rurales"}
COLORES = {"banca_multiple": "#0072B2", "empresas_financieras": "#E69F00",
           "cajas_municipales": "#009E73", "cajas_rurales": "#D55E00"}

CICLO3 = ["pbi_var_interanual_pct", "pbi_l3", "pbi_l6"]
MACRO_FIN = ["tasa_activa_tamn", "tasa_desempleo_lima", "ln_tc"]
PREFIJOS_INT = ["pbi_x", "pbi3_x", "pbi6_x"]           # PBI (t), PBI (t-3) y PBI (t-6) x tipo de entidad
INTERACCIONES = [f"{pre}_{s}" for pre in PREFIJOS_INT for s in SEGMENTOS[1:]]
REG_M1 = ["pbi_var_interanual_pct"]
REG_M2 = REG_M1 + MACRO_FIN
REG_M3 = REG_M2 + ["log_creditos_directos", "pbi_l3", "pbi_l6"]
REG_M4 = REG_M3 + INTERACCIONES

ETIQ = {
    "pbi_var_interanual_pct": "Crecimiento interanual del PBI (t)",
    "pbi_l3": "Crecimiento interanual del PBI (t-3)",
    "pbi_l6": "Crecimiento interanual del PBI (t-6)",
    "tasa_activa_tamn": "Tasa activa TAMN (%)",
    "tasa_desempleo_lima": "Desempleo Lima Metropolitana (%)",
    "ln_tc": "Log del tipo de cambio",
    "log_creditos_directos": "Log de créditos directos",
    "pbi_x_empresas_financieras": "PBI (t) x Empresas financieras",
    "pbi_x_cajas_municipales": "PBI (t) x Cajas municipales",
    "pbi_x_cajas_rurales": "PBI (t) x Cajas rurales",
    "pbi3_x_empresas_financieras": "PBI (t-3) x Empresas financieras",
    "pbi3_x_cajas_municipales": "PBI (t-3) x Cajas municipales",
    "pbi3_x_cajas_rurales": "PBI (t-3) x Cajas rurales",
    "pbi6_x_empresas_financieras": "PBI (t-6) x Empresas financieras",
    "pbi6_x_cajas_municipales": "PBI (t-6) x Cajas municipales",
    "pbi6_x_cajas_rurales": "PBI (t-6) x Cajas rurales",
    "moros_l1": "Morosidad (t-1)",
    "alivio_covid": "Periodo de alivio Covid-19 (2020-03 a 2021-12)",
}
ORDEN_VARS = list(ETIQ.keys())

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "figure.dpi": 100})


# ----------------------------------------------------------------------------
# 2. UTILIDADES
# ----------------------------------------------------------------------------
def log(mensaje: str) -> None:
    """Imprime en consola y agrega la línea al log con fecha y hora UTC."""
    linea = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC] {mensaje}"
    print(linea)
    with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def estrellas(p: float) -> str:
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def _tex(texto) -> str:
    """Escapa caracteres especiales de LaTeX."""
    s = str(texto)
    for a, b in [("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("_", "\\_"),
                 ("#", "\\#"), ("$", "\\$")]:
        s = s.replace(a, b)
    return s.replace("×", "$\\times$").replace("Δ", "$\\Delta$").replace("ρ", "$\\rho$").replace("χ²", "$\\chi^2$")


def escribir_tabla(df: pd.DataFrame, nombre: str, titulo: str, etiqueta: str, nota: str = "") -> None:
    """Guarda la tabla como CSV y como tabla LaTeX (paquete booktabs)."""
    DIR_TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(DIR_TAB / f"{nombre}.csv", index=False, encoding="utf-8")
    cols = list(df.columns)
    lineas = ["\\begin{table}[htbp]", "\\centering", f"\\caption{{{_tex(titulo)}}}", f"\\label{{{etiqueta}}}",
              "\\small", "\\begin{tabular}{l" + "r" * (len(cols) - 1) + "}", "\\toprule",
              " & ".join(_tex(c) for c in cols) + " \\\\", "\\midrule"]
    for _, fila in df.iterrows():
        lineas.append(" & ".join(_tex(v) for v in fila.tolist()) + " \\\\")
    lineas += ["\\bottomrule", "\\end{tabular}"]
    if nota:
        lineas.append("\\par\\footnotesize \\textit{Nota.} " + _tex(nota))
    lineas.append("\\end{table}")
    (DIR_TAB / f"{nombre}.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def guardar_fig(fig, nombre: str) -> None:
    DIR_FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(DIR_FIG / f"{nombre}.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(DIR_FIG / f"{nombre}.png", dpi=200)
    plt.close(fig)


def sombrear_covid(ax) -> None:
    ax.axvspan(pd.Timestamp(COVID_INI), pd.Timestamp(COVID_FIN), color="gray", alpha=0.18, lw=0)


# ----------------------------------------------------------------------------
# 3. DATOS
# ----------------------------------------------------------------------------
def cargar_datos():
    d = pd.read_csv(ENTRADA, parse_dates=["fecha"])
    # Observación anómala documentada: el archivo de la SBS reporta vigentes = 0 ese mes
    d["anomalia_documentada"] = (d["entidad"] == "Financiera Proempresa") & (d["periodo"] == "2019-06")
    d["morosidad_limpia"] = d["morosidad_pct"].where(~d["anomalia_documentada"])
    d["ln_tc"] = np.log(d["tc_interbancario_prom"])
    d["alivio_covid"] = ((d["fecha"] >= pd.Timestamp(ALIVIO_INI)) &
                         (d["fecha"] <= pd.Timestamp(ALIVIO_FIN))).astype(float)

    # Tabla macro mensual (una fila por mes) y rezagos del ciclo
    macro = (d.drop_duplicates("fecha").set_index("fecha").sort_index()
              [["pbi_var_interanual_pct", "tasa_activa_tamn", "tasa_desempleo_lima", "ln_tc"]].copy())
    esperado = pd.date_range(macro.index.min(), macro.index.max(), freq="MS")
    if not macro.index.equals(esperado):
        raise ValueError("La tabla macro no tiene meses consecutivos: los rezagos serían incorrectos")
    macro["pbi_l3"] = macro["pbi_var_interanual_pct"].shift(3)
    macro["pbi_l6"] = macro["pbi_var_interanual_pct"].shift(6)
    d = d.merge(macro[["pbi_l3", "pbi_l6"]], left_on="fecha", right_index=True, how="left")

    # Interacciones del ciclo con el tipo de entidad (la banca múltiple es la categoría base)
    for s in SEGMENTOS[1:]:
        es_seg = (d["segmento"] == s).astype(float)
        d[f"pbi_x_{s}"] = d["pbi_var_interanual_pct"] * es_seg
        d[f"pbi3_x_{s}"] = d["pbi_l3"] * es_seg
        d[f"pbi6_x_{s}"] = d["pbi_l6"] * es_seg

    d = d.sort_values(["entidad", "fecha"]).reset_index(drop=True)
    d["moros_l1"] = d.groupby("entidad")["morosidad_limpia"].shift(1)   # morosidad del mes anterior (modelo dinámico)
    return d, macro


def ventana(df, ini=VENTANA_INI, fin=FECHA_FIN):
    return df[(df["fecha"] >= pd.Timestamp(ini)) & (df["fecha"] <= pd.Timestamp(fin))]


def serie_ponderada(df, claves):
    """Morosidad agregada = suma de cartera atrasada / suma de créditos (ponderada por tamaño)."""
    g = (df.groupby(claves + ["fecha"])
           .agg(atrasada=("cartera_atrasada_miles", "sum"), creditos=("creditos_directos_miles", "sum"))
           .reset_index())
    g["morosidad"] = g["atrasada"] / g["creditos"] * 100
    return g


# ----------------------------------------------------------------------------
# 4. ESTIMACIÓN
# ----------------------------------------------------------------------------
def corregir_psd(V):
    """
    Si la covarianza no es semidefinida positiva (puede pasar con la doble agrupación), se recortan los
    autovalores negativos a cero (Cameron, Gelbach y Miller, 2011). Devuelve (covarianza, ¿se corrigió?).
    """
    V = (V + V.T) / 2
    w, Q = np.linalg.eigh(V)
    if w.min() >= -1e-10 * max(np.abs(w).max(), 1e-12):
        return V, False
    return (Q * np.clip(w, 0, None)) @ Q.T, True


class ResultadoAjustado:
    """Resultado con covarianza corregida; conserva los atributos que usa el resto del script."""

    def __init__(self, res, cov):
        self.params = res.params
        self.cov = pd.DataFrame(cov, index=res.cov.index, columns=res.cov.columns)
        self.std_errors = pd.Series(np.sqrt(np.diag(cov)), index=res.params.index)
        z = (self.params / self.std_errors).abs()
        self.pvalues = pd.Series([math.erfc(v / math.sqrt(2)) for v in z], index=res.params.index)
        self.nobs = res.nobs
        self.entity_info = res.entity_info
        self.rsquared_within = res.rsquared_within
        self.f_pooled = res.f_pooled


def estimar(df, y, regresores, cov="entidad", etiqueta=""):
    """Panel con efectos fijos por entidad. cov: 'entidad', 'doble' (entidad y mes) o 'dk' (Driscoll-Kraay)."""
    x = df.dropna(subset=[y] + regresores).set_index(["entidad", "fecha"]).sort_index()
    mod = PanelOLS(x[y], x[regresores], entity_effects=True, drop_absorbed=True)
    if cov == "entidad":
        res = mod.fit(cov_type="clustered", cluster_entity=True)
    elif cov == "doble":
        res = mod.fit(cov_type="clustered", cluster_entity=True, cluster_time=True)
    else:
        res = mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=BANDA_DK)
    V, corregida = corregir_psd(res.cov.values)
    if corregida:
        log(f"ADVERTENCIA: la covarianza '{cov}' no era semidefinida positiva ({etiqueta or 'modelo'}); "
            f"se aplicó la corrección de autovalores (Cameron, Gelbach y Miller, 2011)")
        return ResultadoAjustado(res, V)
    return res


def efecto_acumulado(res, nombres):
    """Suma de coeficientes (efecto acumulado del ciclo) con su error estándar (forma cuadrática)."""
    unos = np.ones(len(nombres))
    est = float(res.params[nombres].sum())
    se = float(np.sqrt(unos @ res.cov.loc[nombres, nombres].values @ unos))
    return est, se


def efecto_largo_plazo(res, ciclo, rezago="moros_l1"):
    """
    Modelo dinámico: y_t = rho*y_(t-1) + sum(b_j * ciclo_j) + ...
    Efecto de largo plazo = sum(b_j) / (1 - rho). El error estándar usa el método delta:
    gradiente respecto de cada b_j = 1/(1-rho); respecto de rho = sum(b_j)/(1-rho)^2.
    """
    nombres = ciclo + [rezago]
    b = res.params[nombres].values
    rho, s = float(b[-1]), float(b[:-1].sum())
    g = np.append(np.ones(len(ciclo)) / (1 - rho), s / (1 - rho) ** 2)
    se = float(np.sqrt(g @ res.cov.loc[nombres, nombres].values @ g))
    return s / (1 - rho), se, rho


def prueba_wald(res, nombres):
    """Prueba conjunta H0: todos los coeficientes de `nombres` son cero. Devuelve (estadístico chi2, gl, p)."""
    b = res.params[nombres].values
    V = res.cov.loc[nombres, nombres].values
    w = float(b @ np.linalg.pinv(V) @ b)
    return w, len(nombres), float(chi2.sf(w, len(nombres)))


def n_entidades(res) -> int:
    return int(res.entity_info["total"])


def fila_robustez(nombre, res, terminos):
    est, se = efecto_acumulado(res, terminos)
    return {"Especificación": nombre, "Efecto acumulado (pp)": est, "Error estándar": se,
            "IC95% inferior": est - 1.96 * se, "IC95% superior": est + 1.96 * se,
            "Observaciones": int(res.nobs), "Entidades": n_entidades(res)}


def tabla_regresion(modelos):
    variables = [v for v in ORDEN_VARS if any(v in r.params.index for _, r in modelos)]
    filas = []
    for v in variables:
        fc, fe = {"Variable": ETIQ[v]}, {"Variable": ""}
        for titulo, r in modelos:
            if v in r.params.index:
                fc[titulo] = f"{r.params[v]:.3f}{estrellas(r.pvalues[v])}"
                fe[titulo] = f"({r.std_errors[v]:.3f})"
            else:
                fc[titulo], fe[titulo] = "", ""
        filas += [fc, fe]
    for etiqueta, fn in [("Observaciones", lambda r: f"{int(r.nobs):,}"),
                         ("Entidades", lambda r: f"{n_entidades(r)}"),
                         ("R2 intragrupo", lambda r: f"{r.rsquared_within:.3f}")]:
        filas.append({"Variable": etiqueta, **{t: fn(r) for t, r in modelos}})
    filas.append({"Variable": "Prueba F de efectos fijos (p-valor)",
                  **{t: f"{r.f_pooled.stat:.1f} ({r.f_pooled.pval:.3f})" for t, r in modelos}})
    filas.append({"Variable": "Efectos fijos de entidad", **{t: "Sí" for t, _ in modelos}})
    return pd.DataFrame(filas)


def leer_diccionario(ruta):
    """Lee diccionario_variables.md (tabla markdown) y devuelve {variable: {unidad, frecuencia, fuente, ...}}."""
    dic = {}
    if not ruta.exists():
        return dic
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("| `"):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split(" | ")]
        if len(celdas) >= 6:
            dic[celdas[0].strip("`")] = {"definicion": celdas[1], "unidad": celdas[2], "frecuencia": celdas[3],
                                         "fuente": celdas[4], "url": celdas[5]}
    return dic


# ----------------------------------------------------------------------------
# 5. FIGURAS
# ----------------------------------------------------------------------------
def fig01_tendencias(seg, sis, macro):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6.6), sharex=True, gridspec_kw={"height_ratios": [3, 1.4]})
    for s in SEGMENTOS:
        g = seg[seg["segmento"] == s]
        a1.plot(g["fecha"], g["morosidad"], color=COLORES[s], lw=1.9, label=NOMBRES_SEG[s])
    a1.plot(sis["fecha"], sis["morosidad"], color="black", ls="--", lw=1.4, label="Total del panel (35 entidades)")
    sombrear_covid(a1)
    a1.set_ylabel("Morosidad ponderada (%)")
    a1.set_title("Morosidad por segmento y ciclo económico, 2018-2025")
    a1.legend(ncol=2, frameon=False, fontsize=8)
    pbi = macro["pbi_var_interanual_pct"]
    a2.plot(pbi.index, pbi.values, color="#333333", lw=1.4)
    a2.axhline(0, color="black", lw=0.8)
    sombrear_covid(a2)
    a2.set_ylabel("PBI, var. interanual (%)")
    a2.xaxis.set_major_locator(mdates.YearLocator())
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a2.set_xlabel("Zona sombreada: marzo a diciembre de 2020 (medidas de alivio por el Covid-19). "
                  "Fuentes: SBS y BCRPData.", fontsize=7.5, color="gray")
    guardar_fig(fig, "fig01_tendencia_morosidad_ciclo")


def fig02_rezagos(seg_wide, macro):
    pbi = macro["pbi_var_interanual_pct"]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ks = list(range(0, 13))
    for s in SEGMENTOS:
        m = seg_wide[s]
        ax.plot(ks, [m.corr(pbi.shift(k)) for k in ks], marker="o", ms=3.5, lw=1.6,
                color=COLORES[s], label=NOMBRES_SEG[s])
    ax.axhline(0, color="black", lw=0.8)
    for k in (3, 6):
        ax.axvline(k, color="gray", ls=":", lw=1)
    ax.set_xlabel("Rezago del crecimiento del PBI (meses)")
    ax.set_ylabel("Correlación con la morosidad ponderada")
    ax.set_title("Correlación cruzada entre morosidad y ciclo económico")
    ax.set_xticks(ks)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    guardar_fig(fig, "fig02_correlacion_cruzada")


def fig03_coeficientes(r_ent, r_dob):
    nombres = [v for v in ORDEN_VARS if v in r_ent.params.index]
    y = np.arange(len(nombres))[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    for res, desp, color, lab in [(r_ent, 0.12, "#0072B2", "Errores agrupados por entidad"),
                                  (r_dob, -0.12, "#D55E00", "Errores agrupados por entidad y mes")]:
        b = res.params[nombres].values
        se = res.std_errors[nombres].values
        ax.errorbar(b, y + desp, xerr=1.96 * se, fmt="o", ms=4, color=color, capsize=2.5, label=lab)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([ETIQ[v] for v in nombres], fontsize=8)
    ax.set_xlabel("Coeficiente (puntos porcentuales de morosidad) e IC 95%")
    ax.set_title("Modelo (3): efectos sobre la morosidad")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    guardar_fig(fig, "fig03_coeficientes_modelo3")


def fig04_robustez(rob):
    r = rob.iloc[::-1].reset_index(drop=True)
    y = np.arange(len(r))
    fig, ax = plt.subplots(figsize=(8.5, 7))
    ax.errorbar(r["Efecto acumulado (pp)"], y,
                xerr=[r["Efecto acumulado (pp)"] - r["IC95% inferior"], r["IC95% superior"] - r["Efecto acumulado (pp)"]],
                fmt="o", ms=4.5, color="#0072B2", capsize=2.5)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(r["Especificación"], fontsize=7)
    ax.set_xlabel("Efecto acumulado de +1 pp de crecimiento del PBI sobre la morosidad (pp) e IC 95%")
    ax.set_title("Robustez del efecto del ciclo económico")
    guardar_fig(fig, "fig04_robustez")


def fig05_tasa_activa(seg, macro):
    """Tasa activa (BCRP) frente a la morosidad ponderada por segmento (SBS)."""
    fig, ax1 = plt.subplots(figsize=(9, 4.8))
    for s in SEGMENTOS:
        g = seg[seg["segmento"] == s]
        ax1.plot(g["fecha"], g["morosidad"], color=COLORES[s], lw=1.8, label=NOMBRES_SEG[s])
    sombrear_covid(ax1)
    ax1.set_ylabel("Morosidad ponderada (%)")
    ax2 = ax1.twinx()
    ax2.plot(macro.index, macro["tasa_activa_tamn"], color="black", ls="--", lw=1.6, label="Tasa activa TAMN (der.)")
    ax2.set_ylabel("TAMN (% efectivo anual)")
    ax2.spines["right"].set_visible(True)
    ax2.grid(False)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, ncol=3, frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    ax1.set_title("Tasa activa y morosidad por segmento, 2018-2025")
    fig.text(0.01, 0.01, "Fuentes: SBS (morosidad) y BCRPData (TAMN). Zona sombreada: marzo a diciembre de 2020.",
             fontsize=7.5, color="gray")
    guardar_fig(fig, "fig05_tasa_activa_y_morosidad")


def fig06_macro(macro):
    """Las series macro descargadas del BCRP por API, tal como entran al modelo."""
    series = [("pbi_var_interanual_pct", "PBI, variación interanual (%)", "#333333"),
              ("tasa_activa_tamn", "Tasa activa TAMN (% efectivo anual)", "#009E73"),
              ("tasa_desempleo_lima", "Desempleo Lima Metropolitana (%)", "#0072B2"),
              ("tc_interbancario_prom", "Tipo de cambio interbancario (S/ por US$)", "#D55E00")]
    fig, axs = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True)
    for ax, (col, titulo, color) in zip(axs.ravel(), series):
        y = np.exp(macro["ln_tc"]) if col == "tc_interbancario_prom" else macro[col]
        ax.plot(macro.index, y, color=color, lw=1.6)
        if col == "pbi_var_interanual_pct":
            ax.axhline(0, color="black", lw=0.8)
        sombrear_covid(ax)
        ax.set_title(titulo, fontsize=9)
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.suptitle("Variables macroeconómicas del BCRPData, 2018-2025", fontsize=10)
    fig.text(0.01, 0.01, "Fuente: BCRPData (API). Zona sombreada: marzo a diciembre de 2020.", fontsize=7.5, color="gray")
    guardar_fig(fig, "fig06_variables_macro_bcrp")


# ----------------------------------------------------------------------------
# 6. PROGRAMA PRINCIPAL
# ----------------------------------------------------------------------------
def main() -> int:
    DIR_TAB.mkdir(parents=True, exist_ok=True)
    DIR_FIG.mkdir(parents=True, exist_ok=True)
    log("=" * 70)
    log(f"INICIO análisis | matrícula {CODIGO_MATRICULA}")
    log(f"Python {sys.version.split()[0]} | pandas {pd.__version__} | numpy {np.__version__} | "
        f"statsmodels {statsmodels.__version__} | linearmodels {linearmodels.__version__} | "
        f"matplotlib {matplotlib.__version__}")
    if not ENTRADA.exists():
        raise FileNotFoundError(f"No existe {ENTRADA}. Ejecute primero 03_limpieza_datos.py desde la raíz del proyecto.")
    hash_base = sha256_archivo(ENTRADA)
    log(f"Hash SHA-256 de la base procesada: {hash_base}")
    if hash_base == HASH_ESPERADO:
        log("Integridad: el hash COINCIDE con el declarado en el README")
    else:
        log("ADVERTENCIA: el hash NO coincide con el declarado en el README (¿se reejecutó el 03 o se editó el archivo?)")

    d, macro = cargar_datos()
    bal = d[d["panel_balanceado"] == 1].copy()
    ok = bal[~bal["anomalia_documentada"]].copy()           # para descriptivos y figuras
    log(f"Base: {len(d)} filas | panel balanceado: {bal['entidad'].nunique()} entidades, {len(bal)} observaciones "
        f"| anomalía documentada excluida: {int(bal['anomalia_documentada'].sum())} fila(s)")

    seg = serie_ponderada(ok, ["segmento"])
    sis = serie_ponderada(ok, [])
    seg_wide = seg.pivot(index="fecha", columns="segmento", values="morosidad")

    # ---- A. Descriptivos (tabla 1) y figuras 1 y 2 ----
    filas = []
    for s in SEGMENTOS:
        x = ok[ok["segmento"] == s]
        m = x["morosidad_limpia"].dropna()
        filas.append({"Segmento": NOMBRES_SEG[s], "Entidades": x["entidad"].nunique(), "Observaciones": len(m),
                      "Media": m.mean(), "Desv. est.": m.std(), "Mín.": m.min(), "P25": m.quantile(.25),
                      "Mediana": m.median(), "P75": m.quantile(.75), "Máx.": m.max(),
                      "Créditos medios (mill. S/)": x["creditos_directos_miles"].mean() / 1000})
    t1f = pd.DataFrame(filas)
    for c in t1f.columns[3:]:
        t1f[c] = t1f[c].map(lambda v: f"{v:,.2f}")
    escribir_tabla(t1f, "tabla1_descriptivos", "Estadísticos descriptivos de la morosidad por segmento (%)",
                   "tab:descriptivos", "Panel balanceado, 2018-01 a 2025-12. Se excluye la observación anómala de "
                   "Financiera Proempresa (2019-06). Fuente: SBS; elaboración propia.")
    log("Tabla 1 (descriptivos) guardada")
    fig01_tendencias(seg, sis, macro)
    fig02_rezagos(seg_wide, macro)
    fig05_tasa_activa(seg, macro)
    fig06_macro(macro)
    log("Figuras 1, 2, 5 y 6 guardadas")

    # ---- B. Colinealidad (tabla 2) ----
    mm = ventana(macro.reset_index()).set_index("fecha")[CICLO3 + MACRO_FIN].dropna()
    Xv = sm.add_constant(mm)
    vif = [variance_inflation_factor(Xv.values, i + 1) for i in range(mm.shape[1])]
    mor_total = sis.set_index("fecha")["morosidad"]
    t2 = pd.DataFrame({"Variable": [ETIQ[c] for c in mm.columns], "VIF": [f"{v:.2f}" for v in vif],
                       "Correlación con la morosidad total":
                           [f"{mor_total.reindex(mm.index).corr(mm[c]):.2f}" for c in mm.columns]})
    escribir_tabla(t2, "tabla2_colinealidad", "Colinealidad entre las variables macro del modelo",
                   "tab:colinealidad", "VIF calculado sobre los 78 meses de 2019-07 a 2025-12.")
    log("Tabla 2 guardada | VIF máximo = %.1f" % max(vif))

    # ---- C. Modelo de panel (tablas 3 y 4; figura 3) ----
    main_df = ventana(bal)
    res = {n: estimar(main_df, "morosidad_limpia", r, etiqueta=f"modelo {n}") for n, r in
           [("(1)", REG_M1), ("(2)", REG_M2), ("(3)", REG_M3), ("(4)", REG_M4)]}
    t3 = tabla_regresion(list(res.items()))
    escribir_tabla(t3, "tabla3_regresiones", "Efecto del ciclo económico sobre la morosidad: panel con efectos fijos",
                   "tab:regresiones", "Variable dependiente: morosidad (%). Panel balanceado de 35 entidades, 2019-07 a "
                   "2025-12. Errores estándar agrupados por entidad entre paréntesis. *** p<0.01, ** p<0.05, * p<0.1. "
                   "Categoría base de las interacciones: banca múltiple.")
    r3_dob = estimar(main_df, "morosidad_limpia", REG_M3, "doble", "modelo 3")
    r3_dk = estimar(main_df, "morosidad_limpia", REG_M3, "dk", "modelo 3")
    r3 = res["(3)"]
    filas = []
    for v in [x for x in ORDEN_VARS if x in r3.params.index]:
        filas.append({"Variable": ETIQ[v], "Coeficiente": f"{r3.params[v]:.3f}",
                      "EE entidad": f"{r3.std_errors[v]:.3f}", "EE entidad y mes": f"{r3_dob.std_errors[v]:.3f}",
                      "EE Driscoll-Kraay": f"{r3_dk.std_errors[v]:.3f}",
                      "p entidad": f"{r3.pvalues[v]:.3f}", "p entidad y mes": f"{r3_dob.pvalues[v]:.3f}",
                      "p Driscoll-Kraay": f"{r3_dk.pvalues[v]:.3f}"})
    escribir_tabla(pd.DataFrame(filas), "tabla4_errores_estandar",
                   "Modelo (3) con tres tipos de errores estándar", "tab:errores",
                   "Las variables macro cambian solo en el tiempo; por eso se comparan errores agrupados por entidad, "
                   "por entidad y mes, y de Driscoll-Kraay (Bartlett, ancho de banda 6 meses).")
    fig03_coeficientes(r3, r3_dob)
    est3, se3 = efecto_acumulado(r3, CICLO3)
    est3d, se3d = efecto_acumulado(r3_dob, CICLO3)
    log(f"Modelo (3): efecto acumulado del ciclo = {est3:.3f} pp (EE entidad {se3:.3f}; EE entidad y mes {se3d:.3f}) | "
        f"N={int(r3.nobs)} | entidades={n_entidades(r3)} | R2 intragrupo={r3.rsquared_within:.3f}")
    log(f"Observaciones: la base del panel tiene {len(bal)}; los modelos con rezagos usan {int(r3.nobs)} "
        f"porque el PBI interanual y sus rezagos solo existen desde 2019-07")
    log("Tablas 3 y 4 y figura 3 guardadas")

    # ---- D. Robustez (tabla 5; figura 4) ----
    filas = [fila_robustez("Modelo (3) base, EE por entidad", r3, CICLO3),
             fila_robustez("Modelo (3), EE por entidad y mes", r3_dob, CICLO3),
             fila_robustez("Modelo (3), EE Driscoll-Kraay", r3_dk, CICLO3)]
    w = main_df.copy()
    lo, hi = w["morosidad_limpia"].quantile([0.01, 0.99])
    w["moros_w"] = w["morosidad_limpia"].clip(lo, hi)
    filas.append(fila_robustez("Morosidad winsorizada (1%-99%)", estimar(w, "moros_w", REG_M3), CICLO3))
    filas.append(fila_robustez("Sin ICBC ni Citibank",
                               estimar(main_df[~main_df["entidad"].isin(["B. ICBC", "Citibank"])],
                                       "morosidad_limpia", REG_M3), CICLO3))
    # Exclusiones del periodo de alivio (los rezagos ya se calcularon antes de excluir meses)
    for nombre, fin in [("Sin marzo-diciembre 2020 (alivio Covid-19)", COVID_FIN),
                        ("Sin marzo 2020 a junio 2022 (alivio, rebote y rezagos)", SIN_COVID_LARGO_FIN)]:
        sub = main_df[(main_df["fecha"] < pd.Timestamp(COVID_INI)) | (main_df["fecha"] > pd.Timestamp(fin))]
        filas.append(fila_robustez(nombre, estimar(sub, "morosidad_limpia", REG_M3), CICLO3))
    filas.append(fila_robustez("Con variable binaria de alivio Covid-19 (2020-03 a 2021-12)",
                               estimar(main_df, "morosidad_limpia", REG_M3 + ["alivio_covid"]), CICLO3))
    filas.append(fila_robustez("Todas las entidades con datos en la ventana (panel no balanceado)",
                               estimar(ventana(d), "morosidad_limpia", REG_M3), CICLO3))

    # Modelo dinámico: con la morosidad del mes anterior
    rd = estimar(main_df, "morosidad_limpia", REG_M3 + ["moros_l1"], etiqueta="modelo dinámico")
    filas.append(fila_robustez("Dinámico (con morosidad rezagada): efecto de corto plazo", rd, CICLO3))
    lp, se_lp, rho = efecto_largo_plazo(rd, CICLO3)
    filas.append({"Especificación": "Dinámico: efecto de largo plazo = suma de coef. / (1 - ρ)",
                  "Efecto acumulado (pp)": lp, "Error estándar": se_lp,
                  "IC95% inferior": lp - 1.96 * se_lp, "IC95% superior": lp + 1.96 * se_lp,
                  "Observaciones": int(rd.nobs), "Entidades": n_entidades(rd)})
    log(f"Modelo dinámico: ρ (persistencia) = {rho:.3f} | corto plazo = {efecto_acumulado(rd, CICLO3)[0]:.3f} pp | "
        f"largo plazo = {lp:.3f} pp (EE {se_lp:.3f})")
    if rho > RHO_ALERTA:
        log(f"ADVERTENCIA: ρ={rho:.3f} > {RHO_ALERTA}; el efecto de largo plazo es muy inestable, interprételo con cautela")

    alt = ventana(bal, VENTANA_ALT_INI)
    filas.append(fila_robustez("Sin rezagos, 2019-01 a 2025-12, con obs. anómala de Proempresa",
                               estimar(alt, "morosidad_pct", REG_M2), REG_M1))
    filas.append(fila_robustez("Sin rezagos, 2019-01 a 2025-12, sin obs. anómala de Proempresa",
                               estimar(alt, "morosidad_limpia", REG_M2), REG_M1))
    for s in SEGMENTOS:
        filas.append(fila_robustez(f"Solo {NOMBRES_SEG[s].lower()} (EE Driscoll-Kraay)",
                                   estimar(main_df[main_df["segmento"] == s], "morosidad_limpia", REG_M3, "dk"), CICLO3))
    rob = pd.DataFrame(filas)
    rob_f = rob.copy()
    for c in ["Efecto acumulado (pp)", "Error estándar", "IC95% inferior", "IC95% superior"]:
        rob_f[c] = rob_f[c].map(lambda v: f"{v:.3f}")
    escribir_tabla(rob_f, "tabla5_robustez", "Robustez del efecto acumulado del ciclo sobre la morosidad",
                   "tab:robustez", "Efecto acumulado = suma de los coeficientes del crecimiento del PBI en t, t-3 y t-6 "
                   "(en las filas sin rezagos, solo el de t), en puntos porcentuales de morosidad por cada punto de "
                   "crecimiento del PBI. IC del 95% con aproximación normal. En el modelo dinámico, el largo plazo "
                   "divide la suma entre (1 - ρ) y su error estándar usa el método delta.")
    fig04_robustez(rob)
    log("Tabla 5 y figura 4 guardadas | efecto acumulado mín.=%.3f | máx.=%.3f" %
        (rob["Efecto acumulado (pp)"].min(), rob["Efecto acumulado (pp)"].max()))

    # ---- E. Pruebas conjuntas (tabla 6) ----
    w1, g1, p1 = prueba_wald(r3, CICLO3)
    w2, g2, p2 = prueba_wald(res["(4)"], INTERACCIONES)
    t6 = pd.DataFrame([
        {"Hipótesis nula": "Los 3 coeficientes del ciclo (t, t-3, t-6) son cero [modelo (3)]",
         "χ²": f"{w1:.2f}", "g.l.": g1, "p-valor": f"{p1:.3f}"},
        {"Hipótesis nula": "Las 9 interacciones del ciclo con el tipo de entidad son cero [modelo (4)]",
         "χ²": f"{w2:.2f}", "g.l.": g2, "p-valor": f"{p2:.3f}"}])
    escribir_tabla(t6, "tabla6_pruebas_conjuntas", "Pruebas conjuntas de Wald", "tab:wald",
                   "Estadístico de Wald con la covarianza agrupada por entidad. Con 35 grupos las pruebas conjuntas "
                   "pueden rechazar en exceso; se interpretan junto con los errores de Driscoll-Kraay.")
    log(f"Wald ciclo = 0: chi2={w1:.2f} (gl={g1}) p={p1:.3f} | Wald interacciones = 0: chi2={w2:.2f} (gl={g2}) p={p2:.3f}")

    # ---- F. Datos y métodos (tablas 7 a 11) ----
    # Tabla 7: descriptivos de las variables explicativas (series macro mensuales y tamaño de la cartera)
    base_mac = d.drop_duplicates("fecha").set_index("fecha").sort_index()
    desc = [("Crecimiento interanual del PBI (%)", base_mac["pbi_var_interanual_pct"]),
            ("Tasa activa TAMN (% efectivo anual)", base_mac["tasa_activa_tamn"]),
            ("Desempleo Lima Metropolitana (%)", base_mac["tasa_desempleo_lima"]),
            ("Tipo de cambio interbancario (S/ por US$)", base_mac["tc_interbancario_prom"]),
            ("Crédito al sector privado en MN (millones de S/)", base_mac["credito_mn_millones"]),
            ("Crédito al sector privado en ME (millones de US$)", base_mac["credito_me_millones_usd"]),
            ("Log de créditos directos por entidad (panel)", bal["log_creditos_directos"])]
    t7 = pd.DataFrame([{"Variable": n, "Observaciones": int(x.count()), "Media": f"{x.mean():,.2f}",
                        "Desv. est.": f"{x.std():,.2f}", "Mín.": f"{x.min():,.2f}", "Máx.": f"{x.max():,.2f}"}
                       for n, x in desc])
    escribir_tabla(t7, "tabla7_descriptivos_macro", "Estadísticos descriptivos de las variables explicativas",
                   "tab:desc-macro", "Las series macro son mensuales (una observación por mes, 2018-01 a 2025-12; el "
                   "crecimiento del PBI empieza en 2019-01). El log de créditos directos es del panel balanceado. "
                   "Fuentes: BCRPData y SBS; elaboración propia.")

    # Tablas 8 y 9: composición del panel balanceado y entidades que quedaron fuera
    info = (d.groupby(["segmento", "entidad"])
              .agg(meses=("periodo", "nunique"), primer=("periodo", "min"), ultimo=("periodo", "max"),
                   balanceada=("panel_balanceado", "max")).reset_index())
    filas = [{"Segmento": NOMBRES_SEG[s], "Entidades distintas": int((info.segmento == s).sum()),
              "En el panel balanceado (96 meses)": int(((info.segmento == s) & (info.balanceada == 1)).sum()),
              "Fuera del panel": int(((info.segmento == s) & (info.balanceada == 0)).sum())} for s in SEGMENTOS]
    filas.append({"Segmento": "Total", "Entidades distintas": len(info),
                  "En el panel balanceado (96 meses)": int((info.balanceada == 1).sum()),
                  "Fuera del panel": int((info.balanceada == 0).sum())})
    escribir_tabla(pd.DataFrame(filas), "tabla8_composicion_panel", "Composición del panel por segmento",
                   "tab:composicion", "Entidades con los cambios de nombre ya homologados. El panel principal solo "
                   "incluye entidades presentes los 96 meses; las demás entraron o salieron del sistema en la ventana.")
    fuera = info[info.balanceada == 0].sort_values(["meses", "entidad"], ascending=[False, True])
    t9 = pd.DataFrame({"Entidad": fuera["entidad"], "Segmento": fuera["segmento"].map(NOMBRES_SEG),
                       "Meses con datos": fuera["meses"], "Primer mes": fuera["primer"], "Último mes": fuera["ultimo"]})
    escribir_tabla(t9, "tabla9_entidades_fuera_panel", "Entidades fuera del panel balanceado",
                   "tab:fuera-panel", "Su exclusión del panel principal implica un sesgo de supervivencia, que se "
                   "evalúa en la robustez con todas las entidades. Compartamos Financiera y Compartamos Banco se "
                   "tratan como entidades distintas porque cambiaron de segmento regulatorio en enero de 2025.")
    log(f"Composición: {len(info)} entidades en total | {int((info.balanceada == 1).sum())} en el panel | "
        f"{int((info.balanceada == 0).sum())} fuera | nombres originales distintos = {d['empresa_crudo'].nunique()}")

    # Tabla 10: cambios de nombre homologados (una fila por nombre usado por la SBS)
    n_nombres = d.groupby("entidad")["empresa_crudo"].nunique()
    h = (d[d["entidad"].isin(n_nombres[n_nombres > 1].index)]
         .groupby(["entidad", "empresa_crudo"]).agg(desde=("periodo", "min"), hasta=("periodo", "max"))
         .reset_index().sort_values(["entidad", "desde"]))
    t10 = h.rename(columns={"entidad": "Entidad homologada", "empresa_crudo": "Nombre en el archivo de la SBS",
                            "desde": "Desde", "hasta": "Hasta"})
    escribir_tabla(t10, "tabla10_homologaciones", "Homologación de cambios de nombre de las entidades",
                   "tab:homologacion", "Un mismo nombre no coexiste con otro de la misma entidad en un mes. Fuente: "
                   "archivos mensuales de la SBS; notas al pie de la SBS para los cambios de denominación social.")

    # Tabla 11: fuentes y variables, leída del diccionario de variables
    dic = leer_diccionario(RUTA_DICC)
    if dic:
        usadas = [("morosidad_pct", "Morosidad por entidad (variable dependiente)"),
                  ("creditos_directos_miles", "Créditos directos por entidad"),
                  ("pbi_var_interanual_pct", "Crecimiento interanual del PBI (ciclo)"),
                  ("tasa_activa_tamn", "Tasa activa TAMN"),
                  ("tasa_desempleo_lima", "Desempleo en Lima Metropolitana"),
                  ("tc_interbancario_prom", "Tipo de cambio interbancario"),
                  ("credito_mn_millones", "Crédito al sector privado en MN"),
                  ("credito_me_millones_usd", "Crédito al sector privado en ME")]
        filas = []
        for var, desc_var in usadas:
            if var not in dic:
                log(f"ADVERTENCIA: la variable {var} no está en {RUTA_DICC.name}")
                continue
            serie = re.search(r"PN\w+", dic[var]["fuente"])
            filas.append({"Variable": desc_var, "Fuente": f"BCRPData, serie {serie.group(0)}" if serie
                          else "SBS, Boletín estadístico", "Vía de extracción": "API REST" if serie
                          else "Descarga programática (XLS)", "Unidad": dic[var]["unidad"],
                          "Frecuencia": dic[var]["frecuencia"]})
        escribir_tabla(pd.DataFrame(filas), "tabla11_fuentes_variables", "Fuentes y variables de la base de datos",
                       "tab:fuentes", "Construida con el código de extracción de este proyecto; ventana 2018-01 a "
                       "2025-12. La llave de unión es entidad y mes. El diccionario completo está en el anexo.")
        log(f"Tabla 11 (fuentes y variables) generada desde {RUTA_DICC.name} | variables={len(filas)}")
    else:
        log(f"ADVERTENCIA: no se encontró {RUTA_DICC.name}; la tabla 11 (fuentes y variables) NO se generó")

    # ---- Control: hash de cada tabla (trazabilidad) ----
    hashes = [(p.name, sha256_archivo(p)) for p in sorted(DIR_TAB.glob("*.csv"))]
    pd.DataFrame(hashes, columns=["archivo", "sha256"]).to_csv(DIR_SAL / "manifiesto_tablas.csv", index=False)
    for nombre, h in hashes:
        log(f"SHA-256 {nombre}: {h}")
    n_fig = len(list(DIR_FIG.glob("*.pdf")))
    log(f"Salidas: {len(hashes)} tablas (CSV y LaTeX) y {n_fig} figuras (PDF y PNG) en {DIR_SAL.name}/")
    log("FIN análisis | errores=0")
    return 0


if __name__ == "__main__":
    try:
        codigo_salida = main()
    except Exception as e:
        log(f"ERROR: {type(e).__name__}: {e}")
        codigo_salida = 1
    if EN_NOTEBOOK:
        print(f"\nTerminado. Código de salida = {codigo_salida} (0 = sin errores)")
    elif codigo_salida != 0:
        sys.exit(codigo_salida)
