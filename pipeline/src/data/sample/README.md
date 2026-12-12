# Muestra local de E2

Esta carpeta se reserva para los CSV generados por una corrida REAL del pipeline.
No se incluye aquí una muestra inventada como si fuera información oficial. Para probar
el flujo sin BigQuery se utiliza `python run_pipeline.py --demo`; los resultados de esa
corrida se guardan en `pipeline/output/` y no deben presentarse como resultados reales.

Antes de entregar, ejecuta la ingesta real, verifica los archivos `analitico_crudo.csv`,
`analitico_limpio.csv` y `registro_limpieza.csv`, y confirma que correspondan a las
2,684 filas del ensamble descrito en E2.
