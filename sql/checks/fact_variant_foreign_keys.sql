-- Every foreign key in the fact table must point at an existing dimension row.
SELECT f.variation_id
FROM fact_variant f
LEFT JOIN dim_gene g USING (gene_key)
LEFT JOIN dim_clinical_significance cs USING (significance_key)
LEFT JOIN dim_review_status r USING (review_status_key)
WHERE g.gene_key IS NULL
   OR cs.significance_key IS NULL
   OR r.review_status_key IS NULL;
