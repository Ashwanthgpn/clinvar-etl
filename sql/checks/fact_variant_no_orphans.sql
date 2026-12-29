-- Every staged variant must make it into the fact table (no rows lost in joins).
SELECT s.variation_id
FROM stg_variants s
LEFT JOIN fact_variant f USING (variation_id)
WHERE f.variation_id IS NULL;
