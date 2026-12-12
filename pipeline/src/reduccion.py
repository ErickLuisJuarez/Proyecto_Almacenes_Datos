"""PASO 4 — REDUCCIÓN DE DIMENSIONALIDAD.

La variable de referencia es apto_proxy: el plantel tiene al menos una computadora
o laptop. Es un proxy operativo, no una etiqueta de funcionamiento del equipo.
Las variables que construyen el proxy no se prueban contra él para evitar circularidad.
"""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


def plantilla_decision(df):
    return pd.DataFrame({
        "Variable": df.columns,
        "Tipo": ["Numérica" if pd.api.types.is_numeric_dtype(df[c]) else "Categórica" for c in df.columns],
        "Técnica(s)": "Revisión descriptiva",
        "Decisión": "Conservar",
        "Justificación": "Se conserva inicialmente; revisar su utilidad según la pregunta de negocio."
    })


def discretizar(serie, cuantiles=4):
    return pd.qcut(serie, q=cuantiles, duplicates="drop")


def chi2_con_efecto(x, y):
    t = pd.crosstab(x, y)
    if min(t.shape) < 2:
        return {"chi2": np.nan, "gl": 0, "p_valor": np.nan, "n": int(t.to_numpy().sum()),
                "v_cramer": np.nan, "celdas_esperadas_menores_a_5": np.nan}
    chi2, p, gl, esperadas = stats.chi2_contingency(t, correction=False)
    n, k = int(t.to_numpy().sum()), min(t.shape) - 1
    return {"chi2": float(chi2), "gl": int(gl), "p_valor": float(p), "n": n,
            "v_cramer": float(np.sqrt(chi2 / (n * k))) if k > 0 else np.nan,
            "celdas_esperadas_menores_a_5": float((esperadas < 5).mean())}


def ajustar_bonferroni(p_valores):
    p = np.asarray(p_valores, dtype=float)
    return np.minimum(1.0, p * len(p))


def correlaciones_redundantes(df, columnas, umbral=0.90):
    m = df[columnas].corr(method="spearman")
    pares = [(a, b, float(m.loc[a, b])) for i, a in enumerate(columnas) for b in columnas[i + 1:]
             if pd.notna(m.loc[a, b]) and abs(m.loc[a, b]) >= umbral]
    return m, pd.DataFrame(pares, columns=["variable_a", "variable_b", "rho"])


def pca_varianza(df, columnas, objetivo=0.85):
    X = df[columnas].apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median()).dropna(axis=1, how="all")
    X = X.loc[:, X.nunique(dropna=True) > 1]
    if X.shape[1] < 2:
        raise ValueError("PCA requiere al menos dos variables numéricas con variación.")
    Xs = StandardScaler().fit_transform(X)
    pca = PCA().fit(Xs)
    varianza = pd.DataFrame({"componente": [f"PC{i + 1}" for i in range(len(pca.explained_variance_ratio_))],
                             "varianza": pca.explained_variance_ratio_,
                             "acumulada": np.cumsum(pca.explained_variance_ratio_)})
    cargas = pd.DataFrame(pca.components_.T, index=X.columns, columns=varianza["componente"])
    n = min(int((varianza["acumulada"] < objetivo).sum() + 1), len(varianza))
    return varianza, cargas, n


def ejecutar(ctx):
    df = ctx["df"].copy()
    cfg = ctx.get("cfg", {}).get("umbrales", {})
    umbral_corr = float(cfg.get("correlacion_redundante", 0.90))
    alpha = float(cfg.get("p_valor", 0.05))
    v_min = float(cfg.get("v_cramer_minimo", 0.10))
    objetivo_pca = float(cfg.get("varianza_pca", 0.85))

    tabla = plantilla_decision(df)
    idx = {v: i for i, v in enumerate(tabla["Variable"])}
    razones = {}
    tecnicas = {}

    # Proxy: presencia de al menos un equipo. No equivale a equipo funcional.
    objetivo = None
    componentes_objetivo = [c for c in ["computadora", "laptop"] if c in df.columns]
    if componentes_objetivo:
        equipos = sum(pd.to_numeric(df[c], errors="coerce").fillna(0) for c in componentes_objetivo)
        objetivo = (equipos > 0).astype("int8").rename("apto_proxy")
        ctx["apto_proxy"] = objetivo
        for c in componentes_objetivo:
            razones[c] = "No usar como predictor de apto_proxy: forma parte de la definición del objetivo; se conserva para análisis descriptivo y estimación de inventario."
            tecnicas[c] = "Regla de negocio; revisión de circularidad"
            tabla.loc[idx[c], "Decisión"] = "Conservar"
    else:
        ctx["apto_proxy"] = None

    numericas = [c for c in df.select_dtypes(include="number").columns
                 if c not in componentes_objetivo and df[c].nunique(dropna=True) > 1]
    pares = pd.DataFrame(columns=["variable_a", "variable_b", "rho"])
    if len(numericas) >= 2:
        _, pares = correlaciones_redundantes(df, numericas, umbral_corr)
        for _, par in pares.iterrows():
            a, b = par["variable_a"], par["variable_b"]
            tecnicas[a] = tecnicas[b] = f"Correlación de Spearman (|rho| >= {umbral_corr:.2f})"
            # No se elimina automáticamente: la decisión depende de la interpretación de cada variable.
            razones.setdefault(a, f"Presenta asociación alta con {b} (rho={par['rho']:.3f}); revisar redundancia antes de modelar.")
            razones.setdefault(b, f"Presenta asociación alta con {a} (rho={par['rho']:.3f}); revisar redundancia antes de modelar.")

    chi_rows = []
    if objetivo is not None:
        for c in df.columns:
            if c in componentes_objetivo or c in ["cct", "id_cct", "nombre", "nombre_escuela"]:
                continue
            s = df[c]
            try:
                if pd.api.types.is_numeric_dtype(s):
                    if s.nunique(dropna=True) < 2:
                        continue
                    x = discretizar(s, cuantiles=4)
                else:
                    x = s.astype("string").fillna("SIN DATO")
                valid = x.notna() & objetivo.notna()
                r = chi2_con_efecto(x[valid], objetivo[valid])
                if pd.notna(r["p_valor"]):
                    chi_rows.append({"variable": c, **r})
            except (ValueError, TypeError):
                continue
        if chi_rows:
            p_adj = ajustar_bonferroni([r["p_valor"] for r in chi_rows])
            for r, pa in zip(chi_rows, p_adj):
                r["p_ajustado_bonferroni"] = float(pa)
                tecnicas.setdefault(r["variable"], "Chi-cuadrada; V de Cramér")
                if pa < alpha and r["v_cramer"] >= v_min:
                    razones.setdefault(r["variable"], f"Asociación con apto_proxy después de Bonferroni (p ajustado={pa:.4g}, V={r['v_cramer']:.3f}); conservar para evaluación posterior.")
                else:
                    razones.setdefault(r["variable"], f"No supera simultáneamente p ajustado < {alpha} y V de Cramér >= {v_min}; conservar solo si aporta contexto a una pregunta de negocio.")

    # PCA se usa para explorar estructura entre numéricas, no para borrar variables automáticamente.
    pca_info = None
    if len(numericas) >= 2:
        try:
            var, cargas, n_comp = pca_varianza(df, numericas, objetivo_pca)
            pca_info = {"varianza": var, "cargas": cargas, "componentes": n_comp}
            for c in numericas:
                tecnicas.setdefault(c, "PCA exploratorio sobre numéricas estandarizadas")
                razones.setdefault(c, f"Participa en el análisis PCA; se requieren {n_comp} componente(s) para alcanzar {objetivo_pca:.0%} de varianza. Se conserva la variable original para interpretación.")
        except ValueError as exc:
            ctx["pca_aviso"] = str(exc)

    for c in df.columns:
        if c not in razones:
            if df[c].nunique(dropna=True) <= 1:
                razones[c] = "No presenta variación en esta muestra; se descarta como predictor, aunque se conserva el dato original para trazabilidad."
                tabla.loc[idx[c], "Decisión"] = "Descartar"
                tecnicas[c] = "Varianza nula"
            elif c.lower() in {"con_luz", "fn_nombre"}:
                razones[c] = "Variable sin aporte útil según el diagnóstico de calidad documentado en E2."
                tabla.loc[idx[c], "Decisión"] = "Descartar"
                tecnicas[c] = "Revisión de faltantes y varianza"
            else:
                razones[c] = "Se conserva porque aporta información descriptiva o contexto para al menos una pregunta de negocio; no se elimina solo por una prueba estadística."
                tecnicas.setdefault(c, "Perfilamiento y criterio del negocio")

    tabla["Técnica(s)"] = tabla["Variable"].map(tecnicas).fillna("Perfilamiento y criterio del negocio")
    tabla["Justificación"] = tabla["Variable"].map(razones)
    ctx["tabla_decision"] = tabla
    ctx["chi2_resultados"] = pd.DataFrame(chi_rows)
    ctx["pares_correlacion"] = pares
    ctx["pca_resultados"] = pca_info
    print(f"    reducción: {len(tabla)} variables evaluadas; objetivo={ 'apto_proxy' if objetivo is not None else 'no disponible' }")
    return ctx