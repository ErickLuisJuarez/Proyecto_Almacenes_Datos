

-- 1) Conteo de filas por tabla (esperado: ninguna en 0; hechos = 2,684)
SELECT 'dim_cct' AS tabla, COUNT(*) AS filas FROM eq_dw.dim_cct
UNION ALL SELECT 'dim_geografica', COUNT(*) FROM eq_dw.dim_geografica
UNION ALL SELECT 'dim_fecha', COUNT(*) FROM eq_dw.dim_fecha
UNION ALL SELECT 'dim_marginacion', COUNT(*) FROM eq_dw.dim_marginacion
UNION ALL SELECT 'dim_perfil_hardware', COUNT(*) FROM eq_dw.dim_perfil_hardware
UNION ALL SELECT 'fact_infraestructura_escolar', COUNT(*) FROM eq_dw.fact_infraestructura_escolar;

-- 2) Llaves huerfanas en la tabla de hechos (esperado: 0 en cada columna)
SELECT
    COUNTIF(c.sk_cct IS NULL) AS huerfanas_cct,
    COUNTIF(g.sk_geografica IS NULL) AS huerfanas_geografica,
    COUNTIF(f.sk_fecha IS NULL) AS huerfanas_fecha,
    COUNTIF(m.sk_marginacion IS NULL) AS huerfanas_marginacion,
    COUNTIF(p.sk_perfil_hardware IS NULL) AS huerfanas_perfil_hardware
FROM eq_dw.fact_infraestructura_escolar AS h
LEFT JOIN eq_dw.dim_cct AS c ON h.sk_cct = c.sk_cct
LEFT JOIN eq_dw.dim_geografica AS g ON h.sk_geografica = g.sk_geografica
LEFT JOIN eq_dw.dim_fecha AS f ON h.sk_fecha = f.sk_fecha
LEFT JOIN eq_dw.dim_marginacion AS m ON h.sk_marginacion = m.sk_marginacion
LEFT JOIN eq_dw.dim_perfil_hardware AS p ON h.sk_perfil_hardware = p.sk_perfil_hardware;

-- 3) Unicidad del grano: una fila por CCT por ciclo escolar (esperado: 0 filas)
SELECT
    sk_cct,
    sk_fecha,
    COUNT(*) AS repeticiones
FROM eq_dw.fact_infraestructura_escolar
GROUP BY sk_cct, sk_fecha
HAVING COUNT(*) > 1;

-- 4) Llaves foraneas nulas en el hecho (esperado: 0)
SELECT
    COUNTIF(
        sk_cct IS NULL
        OR sk_geografica IS NULL
        OR sk_fecha IS NULL
        OR sk_marginacion IS NULL
        OR sk_perfil_hardware IS NULL
    ) AS llaves_nulas
FROM eq_dw.fact_infraestructura_escolar;
