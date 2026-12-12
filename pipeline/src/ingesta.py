"""PASO 1 — INGESTA. Lee el ensamble de staging o genera datos de demostración."""
import numpy as np
import pandas as pd


def _datos_demo(semilla=42, n=2684):
    rng = np.random.default_rng(semilla)
    entidades = ["GUERRERO", "ZACATECAS", "CHIHUAHUA", "OAXACA", "PUEBLA"]
    ambitos = rng.choice(["RURAL", "URBANO"], n, p=[.71, .29])
    comp = np.where(rng.random(n) < .3662, 0, np.clip(rng.poisson(5, n), 1, 140))
    lap = np.where(rng.random(n) < .7537, 0, rng.poisson(1.5, n))
    df = pd.DataFrame({
        "cct": [f"DEMO{i:08d}" for i in range(n)],
        "anio": rng.choice([2020, 2021, 2022], n),
        "nombre": [f"Plantel de demostración {i+1}" for i in range(n)],
        "nivel": rng.choice(["PREESCOLAR", "PRIMARIA", "SECUNDARIA"], n, p=[.494, .396, .11]),
        "entidad_federativa_etq": rng.choice(entidades, n),
        "municipio": rng.choice(["MUNICIPIO A", "MUNICIPIO B", "MUNICIPIO C"], n),
        "ambito": ambitos,
        "computadora": comp,
        "laptop": lap,
        "silla": np.clip(rng.lognormal(3.8, .9, n).astype(int), 0, 1117),
        "pizarron": rng.integers(0, 12, n),
        "wc_alumnos": rng.integers(0, 5, n),
        "wc_alumnas": rng.integers(0, 6, n),
        "internet": np.where((ambitos == "RURAL") & (rng.random(n) < .748), "SIN INTERNET",
                    np.where(rng.random(n) < .60, "CON INTERNET", "SIN INTERNET")),
        "con_luz": "CON LUZ",
        "fn_nombre": np.nan,
        "num_aulas": rng.integers(1, 20, n),
        "estructuras_atipicas": rng.integers(0, 3, n),
        "num_edificios": rng.integers(1, 6, n),
        "anio_creacion": rng.integers(1960, 2020, n),
        "im_2020_entidad": rng.uniform(10, 23, n),
        "gm_2020_entidad": rng.choice(["MUY BAJA", "BAJA", "MEDIA", "ALTA", "MUY ALTA"], n),
        "monto_pef_sep_2026": rng.uniform(1e6, 1e8, n)
    })
    return df


def ejecutar(ctx):
    if ctx.get("demo"):
        ctx["df"] = _datos_demo(ctx["cfg"].get("semilla", 42))
        print("    usando datos SINTÉTICOS; no representan resultados del proyecto")
        return ctx

    cfg = ctx["cfg"]
    proyecto = cfg["proyecto_gcp"]
    staging = cfg["datasets"]["staging"]
    vista = cfg.get("vista_ensamble", "eda_ensamble_crudo")
    from google.cloud import bigquery
    cliente = bigquery.Client(project=proyecto)
    consulta = f"SELECT * FROM `{proyecto}.{staging}.{vista}`"
    ctx["df"] = cliente.query(consulta).to_dataframe()
    if ctx["df"].empty:
        raise RuntimeError(f"La vista {proyecto}.{staging}.{vista} no devolvió registros.")
    return ctx
