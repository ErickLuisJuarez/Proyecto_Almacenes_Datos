"""PASO 6 — CARGA. Ejecuta los scripts SQL de creación, ETL, validación y DataMart."""
from pathlib import Path


def ejecutar(ctx):
    if ctx.get("demo"):
        print("    carga omitida: una corrida demo no modifica BigQuery")
        return ctx
    cfg = ctx["cfg"]
    from google.cloud import bigquery
    cliente = bigquery.Client(project=cfg["proyecto_gcp"])
    raiz = Path(__file__).resolve().parents[2]
    scripts = ["01_ddl_dw.sql", "02_etl_poblar_dw.sql", "03_validaciones_dw.sql", "04_consultas_datamart.sql"]
    resultados = {}
    for nombre in scripts:
        sql = (raiz / "sql" / nombre).read_text(encoding="utf-8")
        job = cliente.query(sql, location=cfg.get("ubicacion", "US"))
        job.result()
        resultados[nombre] = {"job_id": job.job_id, "filas": job.num_dml_affected_rows}
    ctx["carga_resultados"] = resultados
    return ctx
