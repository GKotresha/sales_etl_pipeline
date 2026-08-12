"""
Pipeline orchestrator: wires extract -> transform -> load together,
with timing, error handling, and a run summary. This is the entry point
you'd hand to a scheduler (cron, Airflow, Prefect, etc).

Usage:
    python -m src.pipeline
    python -m src.pipeline --source data/raw/sales_data.csv
"""
import argparse
import sys
import time
from pathlib import Path

from src import config, extract, load, transform
from src.logger import get_logger

logger = get_logger(__name__)


class PipelineError(Exception):
    pass


def run_pipeline(source_path: Path = None) -> dict:
    start = time.time()
    logger.info("=" * 60)
    logger.info("Pipeline run started")

    try:
        raw_df = extract.extract_sales_data(source_path)
    except extract.ExtractionError as e:
        logger.error(f"Extraction failed: {e}")
        raise PipelineError(str(e)) from e

    clean_df, rejects_df = transform.clean_sales_data(raw_df)

    if clean_df.empty:
        logger.error("No valid rows survived transformation — aborting load")
        raise PipelineError("Transformation produced zero clean rows")

    dim_product_df = transform.build_dim_product(clean_df)
    daily_summary_df = transform.build_daily_summary(clean_df)

    load.load_to_warehouse(clean_df, dim_product_df, rejects_df)
    load.export_processed_csvs(clean_df, dim_product_df, daily_summary_df, rejects_df)

    elapsed = round(time.time() - start, 2)
    summary = {
        "raw_rows": len(raw_df),
        "clean_rows": len(clean_df),
        "rejected_rows": len(rejects_df),
        "products": len(dim_product_df),
        "elapsed_seconds": elapsed,
    }

    logger.info(f"Pipeline run finished in {elapsed}s | {summary}")
    logger.info("=" * 60)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Sales ETL pipeline")
    parser.add_argument("--source", type=str, default=None,
                         help="Path to source CSV (defaults to data/raw/sales_data.csv)")
    args = parser.parse_args()

    source_path = Path(args.source) if args.source else None

    try:
        summary = run_pipeline(source_path)
    except PipelineError as e:
        logger.error(f"Pipeline aborted: {e}")
        sys.exit(1)

    print("\nPipeline run summary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
