-- Which genes have the most pathogenic or likely pathogenic variants?
SELECT g.gene_symbol, count(*) AS pathogenic_variants
FROM fact_variant f
JOIN dim_gene g USING (gene_key)
JOIN dim_clinical_significance cs USING (significance_key)
WHERE cs.significance_group IN ('Pathogenic', 'Likely pathogenic')
  AND g.gene_symbol <> 'UNKNOWN'
GROUP BY g.gene_symbol
ORDER BY pathogenic_variants DESC
LIMIT 10;
