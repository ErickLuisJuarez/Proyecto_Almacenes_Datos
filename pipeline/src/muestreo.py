"""PASO 5 — MUESTREO. Por defecto conserva el universo completo."""
def ejecutar(ctx):
    cfg = ctx["cfg"].get("muestreo", {})
    if not cfg.get("activo", False):
        ctx["muestreo"] = {"aplicado": False, "filas": len(ctx["df"])}
        print("    muestreo no aplicado: se conserva el 100% de los registros")
        return ctx
    n = int(cfg.get("tamano") or 0)
    if n <= 0 or n >= len(ctx["df"]):
        raise ValueError("muestreo.tamano debe ser mayor que cero y menor al total de filas.")
    ctx["df"] = ctx["df"].sample(n=n, random_state=ctx["cfg"].get("semilla", 42)).reset_index(drop=True)
    ctx["muestreo"] = {"aplicado": True, "filas": len(ctx["df"])}
    return ctx
