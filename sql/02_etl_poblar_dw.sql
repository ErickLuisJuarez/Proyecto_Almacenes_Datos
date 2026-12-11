-- ============================================================================
-- 02_etl_poblar_dw.sql
-- ETL idempotente desde Staging (eq_staging.eda_ensamble_crudo) hacia eq_dw
-- Aplica reglas de limpieza documentadas en E2 (preparacion.qmd y ajustes.qmd)
-- ============================================================================

-- 1. Poblar eq_dw.dim_cct
-- Corrige el corrimiento de captura en el plantel '08DJN0231Q' (Hallazgo 2)
CREATE OR REPLACE TABLE eq_dw.dim_cct AS
SELECT
    ROW_NUMBER() OVER (ORDER BY id_cct) AS sk_cct,
    id_cct,
    nombre_escuela,
    nivel_educativo
FROM (
    SELECT DISTINCT
        TRIM(cct) AS id_cct,
        CASE
            WHEN TRIM(cct) = '08DJN0231Q' THEN 'SIN NOMBRE REGISTRADO'
            ELSE COALESCE(NULLIF(TRIM(nombre), ''), 'SIN NOMBRE REGISTRADO')
        END AS nombre_escuela,
        UPPER(TRIM(nivel)) AS nivel_educativo
    FROM eq_staging.eda_ensamble_crudo
    WHERE cct IS NOT NULL
);

-- 2. Poblar eq_dw.dim_geografica
-- Granularidad verificada en E2: 19 entidades federativas y 392 municipios
CREATE OR REPLACE TABLE eq_dw.dim_geografica AS
SELECT
    ROW_NUMBER() OVER (ORDER BY entidad, municipio) AS sk_geografica,
    CONCAT(entidad, '_', REPLACE(municipio, ' ', '_')) AS id_inegi,
    entidad,
    municipio,
    'NO DISPONIBLE (NIVEL MUNICIPIO)' AS localidad
FROM (
    SELECT DISTINCT
        UPPER(TRIM(entidad_federativa_etq)) AS entidad,
        UPPER(TRIM(COALESCE(NULLIF(TRIM(municipio), ''), 'SIN MUNICIPIO'))) AS municipio
    FROM eq_staging.eda_ensamble_crudo
);

-- 3. Poblar eq_dw.dim_fecha
CREATE OR REPLACE TABLE eq_dw.dim_fecha AS
SELECT
    SAFE_CAST(anio AS INT64) * 100 + 9 AS sk_fecha,
    CONCAT(CAST(anio AS STRING), '-', CAST(SAFE_CAST(anio AS INT64) + 1 AS STRING)) AS ciclo_escolar,
    CAST(anio AS STRING) AS anio,
    '09' AS mes
FROM (
    SELECT DISTINCT anio
    FROM eq_staging.eda_ensamble_crudo
    WHERE anio IS NOT NULL
);

-- 4. Poblar eq_dw.dim_marginacion (Contexto estatal CONAPO 2020)
CREATE OR REPLACE TABLE eq_dw.dim_marginacion AS
SELECT
    ROW_NUMBER() OVER (ORDER BY entidad) AS sk_marginacion,
    CONCAT('CONAPO_2020_', entidad) AS id_marginacion,
    indice_marginacion,
    grado_marginacion
FROM (
    SELECT DISTINCT
        UPPER(TRIM(entidad_federativa_etq)) AS entidad,
        SAFE_CAST(im_2020_entidad AS FLOAT64) AS indice_marginacion,
        COALESCE(NULLIF(TRIM(gm_2020_entidad), ''), 'SIN DATO') AS grado_marginacion
    FROM eq_staging.eda_ensamble_crudo
);

-- 5. Poblar eq_dw.dim_perfil_hardware (Segmentacion operativa para ISOs - P3)
CREATE OR REPLACE TABLE eq_dw.dim_perfil_hardware AS
SELECT 1 AS sk_perfil_hardware, 'PERF_0' AS id_perfil_hardware, 'Sin equipamiento (Dotacion inicial)' AS nombre_perfil, 'C0' AS cluster_id
UNION ALL
SELECT 2, 'PERF_1', 'Laboratorio basico sin internet (ISO Offline)', 'C1'
UNION ALL
SELECT 3, 'PERF_2', 'Laboratorio basico con internet (ISO Estandar)', 'C2'
UNION ALL
SELECT 4, 'PERF_3', 'Laboratorio consolidado (>=10 equipos)', 'C3';

-- 6. Poblar eq_dw.fact_infraestructura_escolar
-- Conserva ceros estructurales en computadora/laptop y calcula ahorro a $2,500 MXN/equipo
CREATE OR REPLACE TABLE eq_dw.fact_infraestructura_escolar AS
WITH base AS (
    SELECT
        TRIM(cct) AS id_cct,
        UPPER(TRIM(entidad_federativa_etq)) AS entidad,
        UPPER(TRIM(COALESCE(NULLIF(TRIM(municipio), ''), 'SIN MUNICIPIO'))) AS municipio,
        CAST(anio AS STRING) AS anio,
        COALESCE(SAFE_CAST(computadora AS INT64), 0) AS computadora,
        COALESCE(SAFE_CAST(laptop AS INT64), 0) AS laptop,
        'CON LUZ' AS con_luz,
        COALESCE(NULLIF(UPPER(TRIM(internet)), ''), 'SIN INTERNET') AS internet,
        CAST(NULL AS INT64) AS pob_total,
        COALESCE(SAFE_CAST(monto_pef_sep_2026 AS FLOAT64), 0.0) AS monto_pef_2026
    FROM eq_staging.eda_ensamble_crudo
)
SELECT
    ROW_NUMBER() OVER (ORDER BY b.id_cct, b.anio) AS sk_hecho,
    c.sk_cct,
    g.sk_geografica,
    f.sk_fecha,
    CASE
        WHEN (b.computadora + b.laptop) = 0 THEN 1
        WHEN (b.computadora + b.laptop) BETWEEN 1 AND 9 AND b.internet = 'SIN INTERNET' THEN 2
        WHEN (b.computadora + b.laptop) BETWEEN 1 AND 9 AND b.internet = 'CON INTERNET' THEN 3
        ELSE 4
    END AS sk_perfil_hardware,
    m.sk_marginacion,
    b.computadora,
    b.laptop,
    b.con_luz,
    b.internet,
    b.pob_total,
    b.monto_pef_2026,
    CAST((b.computadora + b.laptop) * 2500.0 AS FLOAT64) AS monto_ahorro_licenciamiento_mxn
FROM base AS b
INNER JOIN eq_dw.dim_cct AS c
    ON b.id_cct = c.id_cct
INNER JOIN eq_dw.dim_geografica AS g
    ON b.entidad = g.entidad AND b.municipio = g.municipio
INNER JOIN eq_dw.dim_fecha AS f
    ON b.anio = f.anio
INNER JOIN eq_dw.dim_marginacion AS m
    ON CONCAT('CONAPO_2020_', b.entidad) = m.id_marginacion;
