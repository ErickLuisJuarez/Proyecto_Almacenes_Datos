-- E2 | Vista integrada sobre el DW de E1
-- No reemplaza ni actualiza la tabla física fact_infraestructura_escolar.

CREATE OR REPLACE VIEW
`proyectoalmacenesdatos.eq_dw.vw_fact_infraestructura_escolar_e2`
AS
SELECT
    h.* EXCEPT (num_aulas, estructuras_atipicas),
    s.num_aulas,
    s.estructuras_atipicas
FROM `proyectoalmacenesdatos.eq_dw.fact_infraestructura_escolar` AS h
JOIN `proyectoalmacenesdatos.eq_dw.dim_cct` AS d
    ON h.sk_cct = d.sk_cct
JOIN `proyectoalmacenesdatos.eq_staging.eda_ensamble_crudo_v2` AS s
    ON TRIM(UPPER(d.id_cct)) = TRIM(UPPER(s.cct));

-- Validación de la vista integrada
SELECT
    COUNT(*) AS total_filas,
    COUNTIF(num_aulas IS NULL) AS aulas_nulas,
    COUNTIF(estructuras_atipicas IS NULL) AS estructuras_nulas
FROM `proyectoalmacenesdatos.eq_dw.vw_fact_infraestructura_escolar_e2`;
