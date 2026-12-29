-- Conditions linked to the most pathogenic variants.
SELECT d.condition_name, count(DISTINCT b.variation_id) AS pathogenic_variants
FROM bridge_variant_condition b
JOIN dim_condition d USING (condition_key)
JOIN fact_variant f USING (variation_id)
JOIN dim_clinical_significance cs USING (significance_key)
WHERE cs.significance_group IN ('Pathogenic', 'Likely pathogenic')
GROUP BY d.condition_name
ORDER BY pathogenic_variants DESC
LIMIT 10;
