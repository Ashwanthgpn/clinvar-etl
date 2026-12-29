-- How well-reviewed is each classification group? Higher stars = more trustworthy.
SELECT
    cs.significance_group,
    round(avg(r.review_stars), 2)                          AS avg_stars,
    round(100.0 * avg((r.review_stars >= 2)::INT), 1)      AS pct_two_stars_or_more
FROM fact_variant f
JOIN dim_clinical_significance cs USING (significance_key)
JOIN dim_review_status r USING (review_status_key)
GROUP BY cs.significance_group
ORDER BY avg_stars DESC;
