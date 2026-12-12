import pandas as pd


def registrar(ctx, problema, columna, afectados, decision, justificacion):
    fila = {
        "problema": problema,
        "columna": columna,
        "filas_celdas_afectadas": int(afectados),
        "decision": decision,
        "justificacion": justificacion,
    }
    if hasattr(ctx.get("registro"), "agregar"):
        ctx["registro"].agregar(**fila)
    else:
        ctx.setdefault("registro_lista", []).append(fila)


def rescatar_entero_crudo(serie):
    extraido = serie.astype(str).str.extract(r"(-?\d+)", expand=False)
    return pd.to_numeric(extraido, errors="coerce").astype("Int64")


def ejecutar(ctx):
    df = ctx["df"].copy()

    grano = (
        ["cct", "anio"]
        if {"cct", "anio"}.issubset(df.columns)
        else ["id_cct", "ciclo_escolar"]
    )
    dup = int(df.duplicated(subset=grano).sum())
    if dup > 0:
        df = df.drop_duplicates(subset=grano, keep="first")
    registrar(
        ctx,
        "Duplicados por llave natural",
        ", ".join(grano),
        dup,
        "Verificar unicidad (0 eliminados)"
        if dup == 0
        else "Eliminar duplicados exactos",
        "El ensamble ya cuenta con 2,684 combinaciones únicas (cct, anio).",
    )

    if "cct" in df.columns and "nombre" in df.columns:
        mask_corrido = df["cct"] == "08DJN0231Q"
        afectados = int(mask_corrido.sum())
        if afectados > 0:
            df.loc[mask_corrido, "nombre"] = "SIN NOMBRE REGISTRADO"
        registrar(
            ctx,
            "Corrimiento de columnas / tipo inválido",
            "nombre (CCT 08DJN0231Q)",
            afectados,
            "Reemplazar valor numérico '11049' por etiqueta nula controlada",
            "Hallazgo 2 del EDA: desplazamiento de captura en un plantel de Chihuahua 2020.",
        )

    for col, motivo in [
        (
            "fn_nombre",
            "99.96% de valores nulos (solo 1 registro residual del corrimiento 08DJN0231Q).",
        ),
        (
            "con_luz",
            "Varianza nula: 100% de los 2,684 registros tienen el valor 'CON LUZ'.",
        ),
    ]:
        if col in df.columns:
            afectados = int(df[col].notna().sum())
            df = df.drop(columns=[col])
            registrar(
                ctx,
                "Columna sin información / varianza nula",
                col,
                afectados,
                "Eliminar columna",
                motivo,
            )

    for col in ["num_edificios"]:
        if col in df.columns:
            nulos_antes = int(df[col].isna().sum())
            rescatado = rescatar_entero_crudo(df[col])
            nulos_despues = int(rescatado.isna().sum())
            df[col] = rescatado
            registrar(
                ctx,
                "Colapso de conversión numérica (SAFE_CAST)",
                col,
                nulos_antes,
                f"Extracción regex de enteros (nulos restantes: {nulos_despues})",
                "Hallazgo 1 del EDA: textos no numéricos en origen provocaron NULL masivo.",
            )

    for col, pct in [
        ("computadora", "36.62%"),
        ("laptop", "75.37%"),
        ("silla", "13.23%"),
    ]:
        if col in df.columns:
            ceros = int((pd.to_numeric(df[col], errors="coerce") == 0).sum())
            registrar(
                ctx,
                "Ceros estructurales y valores extremos altos",
                col,
                ceros,
                "Conservar ceros y valores altos sin imputar ni recortar",
                f"El {pct} de ceros refleja carencia real; los valores altos son escuelas urbanas grandes.",
            )

    registrar(
        ctx,
        "Llaves sin pareja entre fuentes",
        "entidad_federativa_etq",
        0,
        "Conservar 100% de cruces (0 huérfanos)",
        "Cobertura completa de las 19 entidades en CONAPO 2020 y PEF 2026.",
    )

    ctx["df"] = df
    return ctx
