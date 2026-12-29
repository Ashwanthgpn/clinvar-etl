-- One row per gene. Variants with no gene map to an explicit 'UNKNOWN' member,
-- so the fact table never has a null foreign key.
CREATE OR REPLACE TABLE dim_gene AS
WITH genes AS (
    SELECT
        coalesce(gene_symbol, 'UNKNOWN') AS gene_symbol,
        max(gene_id)                     AS gene_id,
        max(hgnc_id)                     AS hgnc_id
    FROM stg_variants
    GROUP BY 1
)
SELECT row_number() OVER (ORDER BY gene_symbol) AS gene_key, *
FROM genes;
