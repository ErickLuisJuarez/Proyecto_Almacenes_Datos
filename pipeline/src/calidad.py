"""PASO 2 — CALIDAD (diagnóstico, no modifica nada). Responsable: Mario."""

import pandas as pd


def tabla_calidad(df):
    """Diagnóstico por variable: tipo, faltantes (y %), valores distintos."""
    return pd.DataFrame(
        {
            "tipo": df.dtypes.astype(str),
            "faltantes": df.isna().sum(),
            "pct_faltantes": (df.isna().mean() * 100).round(2),
            "distintos": df.nunique(),
        }
    )



def atipicos_iqr(serie):
    import pandas as pd

    # Convertir a números y excluir valores nulos
    numerica = pd.to_numeric(serie, errors="coerce")
    validos = numerica.dropna().astype(float)

    # Si no hay datos numéricos, no hay atípicos que evaluar
    if validos.empty:
        mascara = pd.Series(False, index=serie.index)
        return mascara, (float("nan"), float("nan"))

    q1 = float(validos.quantile(0.25))
    q3 = float(validos.quantile(0.75))

    iqr = q3 - q1
    inferior = q1 - 1.5 * iqr
    superior = q3 + 1.5 * iqr

    mascara = (
        (numerica < inferior) | (numerica > superior)
    ).fillna(False)

    return mascara, (float(inferior), float(superior))



def atipicos_z_robusto(serie, umbral=3.5):
    """Puntaje z robusto basado en mediana y MAD: 0.6745 * (x - mediana) / MAD."""
    s = pd.to_numeric(serie, errors="coerce")
    mediana = s.median()
    mad = (s - mediana).abs().median()
    if pd.isna(mad) or mad == 0:
        return pd.Series(False, index=serie.index)
    z_rob = 0.6745 * (s - mediana).abs() / mad
    return (z_rob > umbral).fillna(False)


def verificar_llaves_cruce(df):
    """Detecta registros sin pareja en los cruces estatales con CONAPO 2020 y PEF 2026."""
    sin_marginacion = (
        int(df["im_2020_entidad"].isna().sum())
        if "im_2020_entidad" in df.columns
        else 0
    )
    col_pef = (
        "MONTO_PEF_2026" if "MONTO_PEF_2026" in df.columns else "monto_pef_2026_entidad"
    )
    sin_pef = int(df[col_pef].isna().sum()) if col_pef in df.columns else 0
    return {"sin_cruce_marginacion": sin_marginacion, "sin_cruce_pef": sin_pef}


def detectar_rangos_imposibles(df):
    """Detecta valores fuera de dominio físico o corrimientos de columna."""
    hallazgos = {}
    if "anio_creacion" in df.columns:
        anio = pd.to_numeric(df["anio_creacion"], errors="coerce")
        hallazgos["anio_creacion_invalido"] = int(((anio < 1850) | (anio > 2022)).sum())
    for col in [
        "silla",
        "computadora",
        "laptop",
        "pizarron",
        "wc_alumnos",
        "wc_alumnas",
    ]:
        if col in df.columns:
            val = pd.to_numeric(df[col], errors="coerce")
            hallazgos[f"{col}_negativo"] = int((val < 0).sum())
    if "nombre" in df.columns:
        hallazgos["nombre_numerico_corrido"] = int(
            df["nombre"].astype(str).str.fullmatch(r"\d+(\.\d+)?").sum()
        )
    return hallazgos


def ejecutar(ctx):
    df = ctx["df"]
    grano = (
        ["cct", "anio"]
        if {"cct", "anio"}.issubset(df.columns)
        else ["id_cct", "ciclo_escolar"]
    )
    numericas = df.select_dtypes("number").columns

    diag = {
        "filas": len(df),
        "variables": df.shape[1],
        "nulos_por_columna": df.isna().sum().to_dict(),
        "duplicados_exactos": int(df.duplicated().sum()),
        "duplicados_por_grano": int(df.duplicated(subset=grano).sum()),
        "atipicos_iqr": {c: int(atipicos_iqr(df[c])[0].sum()) for c in numericas},
        "atipicos_z_robusto": {
            c: int(atipicos_z_robusto(df[c]).sum()) for c in numericas
        },
        "llaves_sin_pareja": verificar_llaves_cruce(df),
        "rangos_imposibles": detectar_rangos_imposibles(df),
    }
    ctx["diagnostico"] = diag
    return ctx
