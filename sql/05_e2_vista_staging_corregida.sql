-- E2 | Vista corregida de staging
-- Proyecto: proyectoalmacenesdatos
-- Recupera categorías textuales que se perdían al aplicar SAFE_CAST a INT64.
-- No modifica tablas físicas.

CREATE OR REPLACE VIEW
`proyectoalmacenesdatos.eq_staging.eda_ensamble_crudo_v2` AS
SELECT
    v.* EXCEPT (num_aulas, estructuras_atipicas),
    i.num_aulas AS num_aulas,
    i.estructuras_atipicas AS estructuras_atipicas
FROM `proyectoalmacenesdatos.eq_staging.eda_ensamble_crudo` AS v
INNER JOIN `proyectoalmacenesdatos.eq_staging.Infraestructura` AS i
    ON TRIM(UPPER(CAST(v.cct AS STRING))) =
       TRIM(UPPER(CAST(i.cct AS STRING)))
   AND SAFE_CAST(v.anio AS INT64) =
       SAFE_CAST(i.anio AS INT64);

-- Validación de la vista de staging
SELECT
    COUNT(*) AS total_filas,
    COUNT(DISTINCT cct) AS cct_distintos,
    COUNTIF(num_aulas IS NULL) AS num_aulas_nulos,
    COUNTIF(estructuras_atipicas IS NULL) AS estructuras_atipicas_nulos
FROM `proyectoalmacenesdatos.eq_staging.eda_ensamble_crudo_v2`;
