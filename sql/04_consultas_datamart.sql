
CREATE OR REPLACE TABLE eq_mart.ahorro_presupuesto_municipio AS
SELECT
    geo.entidad,
    geo.municipio,
    COUNT(DISTINCT h.sk_cct) AS total_escuelas,
    COUNTIF((h.computadora + h.laptop) > 0) AS escuelas_aptas_migracion,
    SUM(h.computadora) AS total_computadoras,
    SUM(h.laptop) AS total_laptops,
    SUM(h.computadora + h.laptop) AS parque_reacondicionable,
    ROUND(AVG(IF(h.internet = 'CON INTERNET', 1, 0)) * 100, 2) AS pct_con_internet,
    SUM(h.monto_ahorro_licenciamiento_mxn) AS ahorro_licenciamiento_mxn,
    MAX(h.monto_pef_2026) AS presupuesto_pef_estatal_mxn
FROM eq_dw.fact_infraestructura_escolar AS h
INNER JOIN eq_dw.dim_geografica AS geo
    ON h.sk_geografica = geo.sk_geografica
GROUP BY geo.entidad, geo.municipio;


SELECT
    c.nivel_educativo,
    COUNT(*) AS total_planteles,
    COUNTIF((h.computadora + h.laptop) > 0) AS planteles_aptos,
    ROUND(COUNTIF((h.computadora + h.laptop) > 0) * 100.0 / COUNT(*), 2) AS tasa_aptitud_pct,
    SUM(h.computadora + h.laptop) AS equipos_totales,
    ROUND(
        SUM(h.computadora + h.laptop) * 100.0 / SUM(SUM(h.computadora + h.laptop)) OVER (),
        2
    ) AS participacion_parque_pct
FROM eq_dw.fact_infraestructura_escolar AS h
INNER JOIN eq_dw.dim_cct AS c
    ON h.sk_cct = c.sk_cct
GROUP BY c.nivel_educativo
ORDER BY equipos_totales DESC;


SELECT
    COALESCE(m.grado_marginacion, 'TOTAL GENERAL') AS grado_marginacion,
    COALESCE(geo.entidad, 'SUBTOTAL GRADO') AS entidad,
    COUNT(*) AS planteles,
    COUNTIF((h.computadora + h.laptop) > 0) AS planteles_con_equipo,
    ROUND(AVG(IF(h.internet = 'SIN INTERNET', 1, 0)) * 100, 2) AS pct_sin_internet,
    SUM(h.monto_ahorro_licenciamiento_mxn) AS ahorro_potencial_mxn,
    RANK() OVER (
        PARTITION BY m.grado_marginacion
        ORDER BY SUM(h.monto_ahorro_licenciamiento_mxn) DESC
    ) AS ranking_entidad_en_grado
FROM eq_dw.fact_infraestructura_escolar AS h
INNER JOIN eq_dw.dim_marginacion AS m
    ON h.sk_marginacion = m.sk_marginacion
INNER JOIN eq_dw.dim_geografica AS geo
    ON h.sk_geografica = geo.sk_geografica
GROUP BY GROUPING SETS (
    (m.grado_marginacion, geo.entidad),
    (m.grado_marginacion),
    ()
)
ORDER BY grado_marginacion, ranking_entidad_en_grado;

SELECT
    p.cluster_id,
    p.nombre_perfil,
    COUNT(*) AS total_escuelas,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS porcentaje_planteles,
    SUM(h.computadora + h.laptop) AS total_equipos,
    ROUND(AVG(h.computadora + h.laptop), 2) AS promedio_equipos_por_plantel
FROM eq_dw.fact_infraestructura_escolar AS h
INNER JOIN eq_dw.dim_perfil_hardware AS p
    ON h.sk_perfil_hardware = p.sk_perfil_hardware
GROUP BY p.cluster_id, p.nombre_perfil
ORDER BY p.cluster_id;

SELECT
    COALESCE(entidad, 'TOTAL NACIONAL AUDITADO') AS entidad,
    COALESCE(municipio, 'SUBTOTAL ESTATAL') AS municipio,
    SUM(total_escuelas) AS escuelas,
    SUM(escuelas_aptas_migracion) AS escuelas_aptas,
    SUM(parque_reacondicionable) AS equipos_rescatables,
    SUM(ahorro_licenciamiento_mxn) AS ahorro_total_mxn,
    MAX(presupuesto_pef_estatal_mxn) AS pef_estatal_mxn
FROM eq_mart.ahorro_presupuesto_municipio
GROUP BY ROLLUP(entidad, municipio)
ORDER BY entidad, ahorro_total_mxn DESC;
