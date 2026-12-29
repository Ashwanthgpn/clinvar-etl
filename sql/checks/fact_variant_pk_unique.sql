-- Each variant must appear exactly once in the fact table.
SELECT variation_id, count(*) AS n
FROM fact_variant
GROUP BY variation_id
HAVING count(*) > 1;
