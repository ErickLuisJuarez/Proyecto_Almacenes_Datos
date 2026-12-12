"""Métricas descriptivas utilizadas por las páginas de E2."""
import numpy as np
import pandas as pd


def gini(valores):
    x = np.asarray(pd.Series(valores).dropna(), dtype=float)
    if len(x) == 0 or np.sum(np.abs(x)) == 0:
        return 0.0
    if np.any(x < 0):
        x = x - x.min()
    x = np.sort(x)
    n = len(x)
    return float((2 * np.sum((np.arange(1, n + 1) * x)) / (n * x.sum())) - (n + 1) / n)


def lorenz(valores):
    x = np.sort(np.asarray(pd.Series(valores).dropna(), dtype=float))
    if len(x) == 0 or x.sum() == 0:
        return np.array([0.0, 1.0]), np.array([0.0, 1.0])
    acumulada = np.insert(np.cumsum(x) / x.sum(), 0, 0)
    poblacion = np.linspace(0, 1, len(x) + 1)
    return poblacion, acumulada


def entropia_normalizada(valores):
    s = pd.Series(valores).dropna()
    frecuencias = s.value_counts(normalize=True)
    k = len(frecuencias)
    if k <= 1:
        return 0.0
    h = -(frecuencias * np.log2(frecuencias)).sum()
    return float(h / np.log2(k))


def resumen_numerico(serie):
    s = pd.to_numeric(pd.Series(serie), errors="coerce").dropna()
    if s.empty:
        return {k: np.nan for k in ["n", "media", "mediana", "moda", "media_recortada_10",
                                    "q1", "q3", "p10", "p90", "rango", "desviacion",
                                    "iqr", "mad", "cv", "asimetria", "curtosis"]}
    q1, q3 = s.quantile([.25, .75])
    med = s.median()
    media = s.mean()
    moda = s.mode()
    mad = (s - med).abs().median()
    return {
        "n": int(s.size), "media": float(media), "mediana": float(med),
        "moda": float(moda.iloc[0]) if len(moda) else np.nan,
        "media_recortada_10": float(s.clip(s.quantile(.10), s.quantile(.90)).mean()),
        "q1": float(q1), "q3": float(q3), "p10": float(s.quantile(.10)),
        "p90": float(s.quantile(.90)), "rango": float(s.max() - s.min()),
        "desviacion": float(s.std()), "iqr": float(q3 - q1), "mad": float(mad),
        "cv": float(s.std() / media) if media else np.nan,
        "asimetria": float(s.skew()), "curtosis": float(s.kurt())
    }
