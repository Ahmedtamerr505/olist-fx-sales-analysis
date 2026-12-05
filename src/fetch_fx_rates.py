"""Fetch, cache, and validate historical BRL/USD exchange rates."""

# AI-assisted: reviewed against the project requirements and tested with the live API.

from __future__ import annotations

import json
from importlib import import_module
from pathlib import Path

import pandas as pd

from .config import (
    API_URL,
    BASE_CURRENCY,
    DEFAULT_END_DATE,
    DEFAULT_START_DATE,
    QUOTE_CURRENCY,
    RAW_DIR,
)


def load_exchange_rates(
    raw_dir: Path = RAW_DIR,
    download: bool = False,
    start_date: str = DEFAULT_START_DATE,
    end_date: str = DEFAULT_END_DATE,
) -> pd.DataFrame:
    """Load cached rates, or fetch and cache them when explicitly requested."""
    rates_path = raw_dir / "brl_usd_rates.json"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Prefer the saved response so normal reruns work offline.
    if rates_path.exists() and not download:
        rates_payload = json.loads(rates_path.read_text(encoding="utf-8"))
    elif download:
        # Request the full date range in one call, not one call per order.
        params = {
            "from": start_date,
            "to": end_date,
            "base": BASE_CURRENCY,
            "quotes": QUOTE_CURRENCY,
        }
        try:
            requests = import_module("requests")
        except ImportError:
            # Use Python's standard library if requests is not installed.
            from urllib.parse import urlencode
            from urllib.request import urlopen

            url = f"{API_URL}?{urlencode(params)}"
            with urlopen(url, timeout=60) as response:
                response_content = response.read()
            rates_payload = json.loads(response_content)
        else:
            response = requests.get(API_URL, params=params, timeout=60)
            response.raise_for_status()
            response_content = response.content
            rates_payload = response.json()

        # Keep the original API response so future runs need no network access.
        rates_path.write_bytes(response_content)
    else:
        raise FileNotFoundError(
            f"Missing {rates_path}. Run with --download-rates once while online."
        )

    # Validate the response before using it in a date-based merge.
    rates = pd.DataFrame(rates_payload)
    if rates.empty:
        raise ValueError("Exchange-rate response contains no records.")
    required_columns = {"date", "rate"}
    missing_columns = required_columns.difference(rates.columns)
    if missing_columns:
        raise ValueError(
            "Exchange-rate response is missing columns: "
            + ", ".join(sorted(missing_columns))
        )

    # Normalize dates and numbers, then reject invalid or duplicate observations.
    rates = rates[["date", "rate"]].copy()
    rates["date"] = pd.to_datetime(rates["date"], errors="coerce").dt.normalize()
    rates["rate"] = pd.to_numeric(rates["rate"], errors="coerce")
    if rates[["date", "rate"]].isna().any().any():
        raise ValueError("Exchange-rate data contains invalid dates or rates.")
    if rates["date"].duplicated().any():
        raise ValueError("Exchange-rate data contains duplicate dates.")
    if (rates["rate"] <= 0).any():
        raise ValueError("Exchange rates must be positive values.")

    return rates.sort_values("date").reset_index(drop=True)