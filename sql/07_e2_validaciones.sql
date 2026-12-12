-- E2 | Validaciones de consistencia (solo lectura)
-- Ejecutar después de crear las vistas 01 y 02.

-- 1. Conteo y unicidad en staging corregido
SELECT
  COUNT(*) AS filas,
  COUNT(DISTINCT cct) AS cct_distintos,
  COUNTIF(cct IS NULL) AS cct_nulos,
  COUNTIF(anio IS NULL) AS anio_nulos
FROM `proyectoalmacenesdatos.eq_staging.eda_ensamble_crudo_v2`;

-- 2. Conteo del DW de E1
SELECT
  (SELECT COUNT(*) FROM `proyectoalmacenesdatos.eq_dw.dim_cct`) AS filas_dim_cct,
  (SELECT COUNT(*) FROM `proyectoalmacenesdatos.eq_dw.fact_infraestructura_escolar`) AS filas_fact;

-- 3. Cobertura de claves foráneas en la tabla de hechos
SELECT
  COUNT(*) AS filas_fact,
  COUNTIF(sk_cct IS NULL) AS sk_cct_nulas,
  COUNTIF(d.sk_cct IS NULL) AS hechos_sin_dimension_cct
FROM `proyectoalmacenesdatos.eq_dw.fact_infraestructura_escolar` AS h
LEFT JOIN `proyectoalmacenesdatos.eq_dw.dim_cct` AS d
  ON h.sk_cct = d.sk_cct;

-- 4. Validación de variables recuperadas en la vista E2
SELECT
  COUNT(*) AS total,
  COUNTIF(num_aulas IS NULL) AS aulas_nulas,
  COUNTIF(estructuras_atipicas IS NULL) AS estructuras_nulas
FROM `proyectoalmacenesdatos.eq_dw.vw_fact_infraestructura_escolar_e2`;
