-- How recently were variants last evaluated?
SELECT year(last_evaluated) AS year_evaluated, count(*) AS variants
FROM fact_variant
WHERE last_evaluated IS NOT NULL
GROUP BY 1
ORDER BY 1;
