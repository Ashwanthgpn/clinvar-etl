-- Staging: read every processed Parquet part and keep one row per variant.
-- If the same variation_id appears in more than one chunk, keep the most recently evaluated.
CREATE OR REPLACE TABLE stg_variants AS
SELECT *
FROM read_parquet('{{ processed_glob }}')
QUALIFY row_number() OVER (
    PARTITION BY variation_id
    ORDER BY last_evaluated DESC NULLS LAST, allele_id
) = 1;
