-- ClinVar star ratings are 0 to 4.
SELECT review_status, review_stars
FROM dim_review_status
WHERE review_stars NOT BETWEEN 0 AND 4;
