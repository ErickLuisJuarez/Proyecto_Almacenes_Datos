"""Utilidades compartidas del pipeline."""
from pathlib import Path
from datetime import datetime, timezone
import yaml
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]


def cargar_config(ruta=None):
    archivo = Path(ruta) if ruta else RAIZ / "config.yaml"
    with archivo.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


class Registro:
    def __init__(self):
        self.filas = []

    def agregar(self, **fila):
        self.filas.append(fila)

    def a_dataframe(self):
        return pd.DataFrame(self.filas, columns=[
            "problema", "columna", "filas_celdas_afectadas", "decision", "justificacion"
        ])

    def guardar(self, carpeta):
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / "registro_limpieza.csv"
        self.a_dataframe().to_csv(ruta, index=False, encoding="utf-8")
        return ruta


def equipos(df):
    columnas = [c for c in ("computadora", "laptop") if c in df.columns]
    if not columnas:
        return pd.Series(0, index=df.index, dtype="int64")
    return sum(pd.to_numeric(df[c], errors="coerce").fillna(0) for c in columnas)


def apto_proxy(df):
    return (equipos(df) > 0).astype("int8")
