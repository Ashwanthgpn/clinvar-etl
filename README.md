# ClinVar ETL Pipeline

**A scalable, validation-driven ETL pipeline that transforms NCBI ClinVar genetic variant data into an analytics-ready DuckDB star schema.**

Built with Python, SQL, DuckDB, Pandas and PyArrow.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/Database-DuckDB-yellow)](https://duckdb.org/)
[![SQL](https://img.shields.io/badge/Language-SQL-lightgrey)](https://www.sql.org/)
[![Tests](https://img.shields.io/badge/Testing-Pytest-green)](https://pytest.org/)

## Overview

NCBI ClinVar is a public database containing information about human genetic variants and their relationships with diseases and clinical conditions.

Its downloadable variant summary dataset contains millions of records, multiple genome assemblies, inconsistent missing-value representations, free-text clinical classifications and varying date formats.

Querying the raw dataset directly can be challenging.

This project implements an end-to-end ETL pipeline that extracts ClinVar data, transforms and validates records, stores processed data in Parquet format, and loads it into a DuckDB analytical warehouse.

The pipeline includes automated data-quality checks and reconciliation mechanisms to ensure that records are not silently lost during processing.

## Architecture

```mermaid
flowchart TD
    A[NCBI ClinVar Dataset] --> B[Extract and Download]
    B --> C[MD5 Checksum Verification]
    C --> D[Chunked Processing]
    D --> E[Transform and Standardize]
    E --> F[Data Validation]
    F -->|Valid Records| G[Parquet Storage]
    F -->|Invalid Records| H[Rejected Records CSV]
    G --> I[DuckDB Warehouse]
    I --> J[Star Schema Models]
    J --> K[SQL Data Quality Checks]
    K --> L[Reconciliation]
    L --> M[Analytics Queries]
    L --> N[Pipeline Run Log]
```

## Key Features

### 1. Automated Data Extraction
- Downloads the official ClinVar variant summary dataset from NCBI.
- Verifies downloaded files using NCBI-published MD5 checksums.
- Uses retry mechanisms for transient network failures.
- Avoids unnecessary downloads when a verified copy already exists.

### 2. Chunk-Based Data Processing
- Processes large datasets in configurable chunks.
- Uses Pandas for data manipulation and PyArrow for typed Parquet output.
- Maintains a consistent output schema across chunks.
- Supports limited processing for development and testing.

### 3. Data Transformation
- Standardizes source column names.
- Converts numeric fields into appropriate data types.
- Normalizes missing values.
- Standardizes clinical significance classifications.
- Maps ClinVar review statuses to a 0–4 star scale.
- Converts evaluation dates into standardized date values.
- Filters records to the GRCh38 genome assembly.

### 4. Data Validation and Rejected Records

Implements six validation rules:

- Missing variation identifiers.
- Missing clinical significance.
- Invalid chromosome values.
- Start position greater than stop position.
- Negative submitter counts.
- Evaluation dates in the future.

Invalid records are not silently discarded. They are stored separately with their corresponding rejection reasons.

### 5. DuckDB Star Schema

The pipeline transforms validated records into a dimensional data warehouse.

| Table | Description |
|---|---|
| fact_variant | Central variant fact table |
| dim_gene | Gene information |
| dim_clinical_significance | Clinical significance classifications |
| dim_review_status | Review status and star ratings |
| dim_condition | Clinical condition information |
| bridge_variant_condition | Many-to-many variant-condition relationship |
| pipeline_run_log | Execution history and pipeline statistics |

### 6. Data Quality and Reconciliation

The pipeline implements automated SQL checks for:

- Primary key uniqueness.
- Dimension natural key uniqueness.
- Foreign key integrity.
- Missing or orphaned records.
- Review star validity.
- Bridge table consistency.

Two reconciliation stages verify that:
1. Input records are accounted for across genome assembly filtering, valid records and rejected records.
2. Distinct processed variants match the number of records loaded into the fact table.

### 7. Analytical SQL Queries

The project includes six analytical queries:

1. Top genes with pathogenic variants.
2. Clinical significance distribution.
3. Variant distribution by chromosome.
4. Conditions associated with pathogenic variants.
5. Review quality by clinical significance group.
6. Variant evaluations by year.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.10+ |
| Data Processing | Pandas, PyArrow |
| Database | DuckDB |
| Storage | Parquet, CSV |
| Query Language | SQL |
| Testing | Pytest |
| Code Quality | Ruff |
| CI/CD | GitHub Actions |

## Project Structure

```text
clinvar-etl/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── data/
│   └── sample/
│       └── variant_summary_sample.tsv
│
├── sql/
│   ├── models/
│   ├── checks/
│   └── analysis/
│
├── src/
│   └── clinvar_etl/
│       ├── config.py
│       ├── extract.py
│       ├── transform.py
│       ├── validate.py
│       ├── load.py
│       ├── pipeline.py
│       ├── report.py
│       └── __init__.py
│
├── tests/
├── .gitignore
├── Makefile
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later.
- pip.
- Git (optional).

### 1. Clone the Repository

```bash
git clone https://github.com/Ashwanthgpn/clinvar-etl.git
cd clinvar-etl
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

For Linux/macOS:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -e ".[dev]"
```

Alternatively:

```bash
pip install -r requirements.txt
```

## Running the Pipeline

### Run with Sample Data

```bash
python -m clinvar_etl.pipeline --source sample
```

Uses the bundled synthetic sample dataset and does not require downloading ClinVar.

### Run on a Limited Real Dataset

```bash
python -m clinvar_etl.pipeline --source ncbi --limit 500000
```

Processes the first 500,000 source rows.

### Run on the Full ClinVar Dataset

```bash
python -m clinvar_etl.pipeline --source ncbi
```

Downloads and processes the complete ClinVar variant summary dataset.

### Generate Analytical Reports

```bash
python -m clinvar_etl.report
```

## Testing and Code Quality

Run automated tests:

```bash
pytest -q
```

Run lint checks:

```bash
ruff check src tests
```

The GitHub Actions workflow automatically runs linting, automated tests and the sample pipeline on pushes to the main branch and pull requests.

## Output Files

After execution, generated files are stored under the `data/` directory:

```text
data/
├── raw/
│   └── variant_summary.txt.gz
│
├── processed/
│   └── variants/
│       └── part-*.parquet
│
├── rejected/
│   └── rejected_variants.csv
│
└── warehouse/
    └── clinvar.duckdb
```

Generated data and warehouse files are excluded from Git through `.gitignore`.

## Important Notes

- The bundled sample dataset is synthetic and designed to exercise the pipeline's transformation and validation logic.
- The full dataset is obtained directly from NCBI ClinVar.
- The pipeline currently targets the GRCh38 genome assembly.
- The SQL models are implemented as standalone SQL files and follow a dimensional modelling approach inspired by dbt conventions.

## Future Enhancements

- Incremental data ingestion and change detection.
- Integration with dbt for advanced data transformation workflows.
- Query performance optimization for large datasets.
- Data visualization dashboards.
- Automated monitoring and alerting.
- Cloud-based deployment and orchestration.

## Data Source

NCBI ClinVar: https://www.ncbi.nlm.nih.gov/clinvar/

ClinVar is a publicly accessible database maintained by the National Center for Biotechnology Information (NCBI).

---

## Author

**Ashwanth GPN**

GitHub: https://github.com/Ashwanthgpn

*Building reliable, scalable and analytics-ready data pipelines.*
