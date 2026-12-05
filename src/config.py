"""Shared project paths and settings for the Olist FX sales pipeline.

Paths are anchored to this file's location rather than the shell's working
directory, so the scripts work when launched from the project root or imported
by a notebook. Edit the values below in one place if the data layout, currencies,
or requested API date range changes.
"""

from pathlib import Path

# Resolve the repository root from src/config.py, not from where Python was started.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Keep source data, cached API data, and generated outputs in separate folders.
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
OLIST_RAW_DIR = RAW_DIR / "olist"
PROCESSED_DIR = DATA_DIR / "processed"
FX_RATES_PATH = RAW_DIR / "brl_usd_rates.json"
SALES_OUTPUT_PATH = PROCESSED_DIR / "delivered_sales_with_exchange_rates.csv"

# Frankfurter returns a rate expressed as units of quote currency per base unit.
API_URL = "https://api.frankfurter.dev/v2/rates"
BASE_CURRENCY = "BRL"
QUOTE_CURRENCY = "USD"

# Include the dataset's full purchase-date window plus nearby business days.
DEFAULT_START_DATE = "2016-09-01"
DEFAULT_END_DATE = "2018-10-20"