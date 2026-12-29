-- Natural keys in each dimension must be unique, otherwise fact joins would fan out.
SELECT 'dim_gene' AS dim, gene_symbol AS natural_key FROM dim_gene GROUP BY gene_symbol HAVING count(*) > 1
UNION ALL
SELECT 'dim_clinical_significance', clinical_significance FROM dim_clinical_significance GROUP BY clinical_significance HAVING count(*) > 1
UNION ALL
SELECT 'dim_condition', condition_name FROM dim_condition GROUP BY condition_name HAVING count(*) > 1;
