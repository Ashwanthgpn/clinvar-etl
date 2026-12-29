-- How well-reviewed a classification is, with ClinVar's 0-4 "gold star" rating.
CREATE OR REPLACE TABLE dim_review_status AS
WITH rs AS (
    SELECT DISTINCT coalesce(review_status, 'no assertion provided') AS review_status, review_stars
    FROM stg_variants
)
SELECT row_number() OVER (ORDER BY review_stars DESC, review_status) AS review_status_key, *
FROM rs;
