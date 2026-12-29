-- Bridge rows must point at a real variant and a real condition.
SELECT b.variation_id, b.condition_key
FROM bridge_variant_condition b
LEFT JOIN fact_variant f USING (variation_id)
LEFT JOIN dim_condition d USING (condition_key)
WHERE f.variation_id IS NULL OR d.condition_key IS NULL;
