-- Variant counts per chromosome, in natural chromosome order.
SELECT chromosome, count(*) AS variants
FROM fact_variant
GROUP BY chromosome
ORDER BY try_cast(chromosome AS INTEGER) NULLS LAST, chromosome;
