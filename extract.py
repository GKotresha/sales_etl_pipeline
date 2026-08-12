"""
Extract stage: reads raw source data into a pandas DataFrame.

In a real pipeline this is the layer you'd swap out to pull from an API,
a message queue, S3, or a source database instead of a local CSV — the
rest of the pipeline doesn't need to know or care where the data came from.
"""
import pandas as pd

from src import config
from src.logger import get_logger

logger = get_logger(__name__)


class ExtractionError(Exception):
    """Raised when the source data cannot be read."""


def extract_sales_data(path=None) -> pd.DataFrame:
    path = path or config.RAW_DATA_PATH
    logger.info(f"Extracting data from {path}")

    if not path.exists():
        raise ExtractionError(f"Source file not found: {path}")

    try:
        df = pd.read_csv(path, dtype=str)  # read everything as string first;
        # type coercion happens explicitly in the transform stage, so bad
        # values are caught deliberately instead of silently becoming NaN.
    except Exception as e:
        raise ExtractionError(f"Failed to read source file: {e}") from e

    logger.info(f"Extracted {len(df)} raw rows, {len(df.columns)} columns")
    return df
