.PHONY: install run-sample run-small run-full report test lint clean

install:
	pip install -e ".[dev]"

run-sample:          ## bundled sample, runs in seconds
	python -m clinvar_etl.pipeline --source sample

run-small:           ## first 500k rows of real ClinVar data
	python -m clinvar_etl.pipeline --source ncbi --limit 500000

run-full:            ## the whole ClinVar file
	python -m clinvar_etl.pipeline --source ncbi

report:
	python -m clinvar_etl.report

test:
	pytest -q

lint:
	ruff check src tests

clean:
	rm -rf data/processed data/rejected data/warehouse
