-- ClinVar's raw classification text plus the simplified analysis group.
CREATE OR REPLACE TABLE dim_clinical_significance AS
WITH sig AS (
    SELECT DISTINCT clinical_significance, significance_group
    FROM stg_variants
)
SELECT row_number() OVER (ORDER BY clinical_significance) AS significance_key, *
FROM sig;
