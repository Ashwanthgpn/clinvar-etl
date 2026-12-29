-- Many-to-many link between variants and conditions.
CREATE OR REPLACE TABLE bridge_variant_condition AS
WITH exploded AS (
    SELECT s.variation_id, trim(t.c) AS condition_name
    FROM stg_variants s, unnest(string_split(s.phenotype_list, '|')) AS t(c)
    WHERE s.phenotype_list IS NOT NULL
)
SELECT DISTINCT e.variation_id, d.condition_key
FROM exploded e
JOIN dim_condition d ON d.condition_name = e.condition_name;
