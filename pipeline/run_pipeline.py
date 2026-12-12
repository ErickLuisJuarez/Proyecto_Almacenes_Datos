
#!/usr/bin/env python3
"""Pipeline E2: staging -> limpieza -> reducción -> muestreo -> carga.

  python run_pipeline.py --demo          # prueba sintética
  python run_pipeline.py                 # ejecución real, incluida la carga
  python run_pipeline.py --sin-carga     # ejecución real sin modificar el DW
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import calidad, carga, exportar, ingesta, limpieza, muestreo, reduccion, utils  # noqa: E402

EXPORTAR_DESPUES = {
    "ingesta": "crudo",
    "muestreo": "limpio",
}

PASOS_PREPARACION = [
    ("ingesta", ingesta),
    ("calidad", calidad),
    ("limpieza", limpieza),
    ("reduccion", reduccion),
    ("muestreo", muestreo),
]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--demo",
        action="store_true",
        help="datos sintéticos, sin BigQuery",
    )
    ap.add_argument(
        "--sin-carga",
        action="store_true",
        help="ejecuta preparación, pero no modifica el DW",
    )
    ap.add_argument(
        "--config",
        default=None,
        help="ruta a un config.yaml alternativo",
    )

    args = ap.parse_args()

    ctx = {
        "cfg": utils.cargar_config(args.config),
        "demo": args.demo,
        "df": None,
        "registro": utils.Registro(),
    }

    pasos = list(PASOS_PREPARACION)

    if not args.sin_carga:
        pasos.append(("carga", carga))

    for nombre, modulo in pasos:
        n_in = None if ctx["df"] is None else len(ctx["df"])
        t0 = time.time()

        print(f"[{nombre}]")
        ctx = modulo.ejecutar(ctx)

        n_out = None if ctx["df"] is None else len(ctx["df"])
        print(
            f"    filas entrada={n_in} salida={n_out} "
            f"({time.time() - t0:.1f}s)"
        )

        if nombre in EXPORTAR_DESPUES:
            print(
                f"    exportado: "
                f"{exportar.guardar_dataset(ctx, EXPORTAR_DESPUES[nombre])}"
            )

    ruta = exportar.guardar_registro(ctx)
    print(f"\nRegistro de limpieza guardado en {ruta}")

    if args.sin_carga:
        print("\n[AVISO] Carga omitida: el DW no fue modificado.")


if __name__ == "__main__":
    main()

