-- How are variants spread across classification groups?
SELECT
    cs.significance_group,
    count(*) AS variants,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct_of_total
FROM fact_variant f
JOIN dim_clinical_significance cs USING (significance_key)
GROUP BY cs.significance_group
ORDER BY variants DESC;
