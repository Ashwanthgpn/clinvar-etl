-- Grain: one row per ClinVar variant (variation_id) on the target assembly.
CREATE OR REPLACE TABLE fact_variant AS
SELECT
    s.variation_id,
    s.allele_id,
    g.gene_key,
    cs.significance_key,
    r.review_status_key,
    s.variant_type,
    s.name AS variant_name,
    s.rs_id,
    s.chromosome,
    s.start_pos,
    s.stop_pos,
    s.origin,
    s.number_submitters,
    s.last_evaluated
FROM stg_variants s
JOIN dim_gene g
  ON g.gene_symbol = coalesce(s.gene_symbol, 'UNKNOWN')
JOIN dim_clinical_significance cs
  ON cs.clinical_significance = s.clinical_significance
JOIN dim_review_status r
  ON r.review_status = coalesce(s.review_status, 'no assertion provided')
 AND r.review_stars = s.review_stars;
