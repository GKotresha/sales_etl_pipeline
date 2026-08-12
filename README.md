# Sales ETL Pipeline

A small, complete, production-style **Extract → Transform → Load** pipeline
built with Python, pandas, and SQLite. Designed as a clean reference project
for data engineering fundamentals — not a toy that just reads a CSV and
prints it.

## Why this project

It demonstrates the concepts DE interviews and real pipelines actually care
about, at a scale you can run in seconds:

- **Separation of concerns** — extract / transform / load live in separate
  modules with a clear contract between them, so any stage can be swapped
  (e.g. CSV → API, SQLite → Postgres) without touching the others.
- **Data quality handling** — malformed rows aren't silently dropped or
  crashed on. They're validated, and anything that fails validation is
  routed to a `rejected_records` table with a reason, like a dead-letter
  queue.
- **Idempotency** — re-running the pipeline replaces tables rather than
  appending, so running it twice doesn't double your data.
- **Star-schema-ish output** — a fact table (`fact_sales`) and a dimension
  table (`dim_product`), plus a pre-aggregated `daily_summary` table.
- **Observability** — structured logging to file + console, with a run
  summary (row counts, timing) at the end of every run.
- **Tests** — unit tests for the transform logic (the part with actual
  business rules) and an integration test that runs the whole pipeline
  against a temp file and checks the warehouse.

## Project structure

```
sales_etl_pipeline/
├── data/
│   ├── raw/sales_data.csv        # generated sample source data
│   ├── processed/                # CSV exports of pipeline output
│   └── warehouse.db              # SQLite "warehouse" (created on run)
├── logs/                         # daily log files (created on run)
├── scripts/
│   └── generate_sample_data.py   # creates a realistic, messy sample CSV
├── src/
│   ├── config.py                 # paths, table names, settings
│   ├── logger.py                 # shared logger setup
│   ├── extract.py                # reads raw source data
│   ├── transform.py              # cleans, validates, reshapes data
│   ├── load.py                   # writes to SQLite + processed CSVs
│   └── pipeline.py                # orchestrates the full run (CLI entry point)
├── tests/
│   ├── test_transform.py         # unit tests for cleaning/validation logic
│   └── test_pipeline_integration.py
├── requirements.txt
├── Dockerfile
└── README.md
```

## Data flow

```
raw CSV (messy: nulls, dupes, mixed date formats, mixed-case regions)
      │
      ▼
  EXTRACT  (src/extract.py)   -- reads CSV as strings, fails loudly if missing
      │
      ▼
  TRANSFORM (src/transform.py) -- dedup, type coercion, date parsing,
      │                           region normalization, business-rule
      │                           validation, splits into clean/rejects
      ▼
  LOAD (src/load.py) -- writes fact_sales, dim_product, rejected_records
                         to SQLite + mirrors them as CSVs
```

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

1. Generate the sample (messy, realistic) source data:

   ```bash
   python scripts/generate_sample_data.py
   ```

2. Run the pipeline:

   ```bash
   python -m src.pipeline
   ```

   Or point it at a different source file:

   ```bash
   python -m src.pipeline --source path/to/other_file.csv
   ```

3. Inspect the results:

   ```bash
   python -c "import sqlite3; c = sqlite3.connect('data/warehouse.db'); \
   print(c.execute('SELECT * FROM fact_sales LIMIT 5').fetchall())"
   ```

   Or open `data/warehouse.db` in any SQLite browser (e.g. DB Browser for
   SQLite), or inspect the mirrored CSVs in `data/processed/`.

## Running tests

```bash
pytest -v
```

## Running with Docker

```bash
docker build -t sales-etl .
docker run --rm -v $(pwd)/data:/app/data -v $(pwd)/logs:/app/logs sales-etl
```

## Extending this project (good next steps for practice)

- Swap SQLite for Postgres by changing `load.py`'s connection + `to_sql` call
- Add Airflow/Prefect DAG wrapping `run_pipeline()` for scheduling
- Add a `--incremental` mode that only loads rows newer than the last run
  (watermarking), instead of full-refresh
- Add data quality checks with a library like `great_expectations` or
  `pandera` instead of the hand-rolled validation here
- Partition `data/processed/` output by date for a mini data-lake layout
- Add a `Makefile` with `make run`, `make test`, `make clean` targets
