-- PhenotypeList is pipe-separated ("Breast cancer|Ovarian cancer"), so one variant
-- can relate to many conditions. Split it into a proper dimension.
CREATE OR REPLACE TABLE dim_condition AS
WITH conditions AS (
    SELECT DISTINCT trim(c) AS condition_name
    FROM stg_variants, unnest(string_split(phenotype_list, '|')) AS t(c)
    WHERE phenotype_list IS NOT NULL
      AND trim(c) <> ''
      AND lower(trim(c)) NOT IN ('not provided', 'not specified', 'see cases')
)
SELECT row_number() OVER (ORDER BY condition_name) AS condition_key, condition_name
FROM conditions;
