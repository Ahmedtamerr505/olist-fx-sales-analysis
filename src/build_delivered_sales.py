"""Build the delivered-order sales table and expose a command-line entry point."""

# AI-assisted: reviewed against the project requirements and verified on Olist data.

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .config import OLIST_RAW_DIR, PROJECT_ROOT, SALES_OUTPUT_PATH
from .fetch_fx_rates import load_exchange_rates


def build_delivered_sales(
    raw_dir: Path = OLIST_RAW_DIR,
    output_path: Path = SALES_OUTPUT_PATH,
    download_rates: bool = False,
) -> pd.DataFrame:
    """Aggregate item rows, join delivered orders to FX rates, and save output."""
    # Raw files are read-only inputs; all changes happen in memory or output_path.
    orders_path = raw_dir / "olist_orders_dataset.csv"
    items_path = raw_dir / "olist_order_items_dataset.csv"
    for path in (orders_path, items_path):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required Olist CSV not found: {path}. Extract the Kaggle archive "
                "into data/raw/olist/ before running this pipeline."
            )

    # These are the only source tables needed for order-level sales totals.
    orders = pd.read_csv(orders_path, low_memory=False)
    items = pd.read_csv(items_path, low_memory=False)

    # Check expected columns and order-level uniqueness before merging.
    required_order_columns = {
        "order_id",
        "order_status",
        "order_purchase_timestamp",
    }
    required_item_columns = {"order_id", "order_item_id", "price", "freight_value"}
    if required_order_columns.difference(orders.columns):
        raise ValueError("Orders CSV does not contain all required columns.")
    if required_item_columns.difference(items.columns):
        raise ValueError("Order-items CSV does not contain all required columns.")
    if orders["order_id"].duplicated().any():
        raise ValueError("Orders CSV contains duplicate order_id values.")

    # Parse dates and numeric values in memory; fail rather than silently drop bad items.
    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"], errors="coerce"
    )
    items["price"] = pd.to_numeric(items["price"], errors="coerce")
    items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce")
    if items[["order_id", "order_item_id", "price", "freight_value"]].isna().any().any():
        raise ValueError("Order-items CSV contains missing or invalid required values.")

    # An order can have many item rows, so total them before joining to orders.
    item_summary = (
        items.groupby("order_id", as_index=False)
        .agg(
            product_sales_brl=("price", "sum"),
            freight_brl=("freight_value", "sum"),
            item_count=("order_item_id", "count"),
        )
    )
    item_summary["total_brl"] = (
        item_summary["product_sales_brl"] + item_summary["freight_brl"]
    )

    # Keep delivered orders and use the purchase day for currency conversion.
    delivered_orders = orders.loc[orders["order_status"].eq("delivered")].copy()
    if delivered_orders["order_purchase_timestamp"].isna().any():
        raise ValueError("Delivered orders contain invalid purchase timestamps.")
    delivered_orders["purchase_date"] = (
        delivered_orders["order_purchase_timestamp"].dt.normalize()
    )

    # The aggregation makes this one-to-one and prevents order rows multiplying.
    sales = delivered_orders.merge(
        item_summary,
        on="order_id",
        how="inner",
        validate="one_to_one",
    )

    # The FX cache is stored beside the Olist folder under data/raw/.
    rates = load_exchange_rates(raw_dir.parent, download=download_rates)

    # Use the latest available rate on or before each purchase date.
    sales = pd.merge_asof(
        sales.sort_values("purchase_date"),
        rates,
        left_on="purchase_date",
        right_on="date",
        direction="backward",
    )
    if sales["rate"].isna().any():
        missing_count = int(sales["rate"].isna().sum())
        raise ValueError(
            f"No prior exchange rate was found for {missing_count} delivered orders. "
            "Check the cached API date range."
        )

    # Rates are USD per BRL, so multiplication converts each amount to USD.
    sales["product_sales_usd"] = sales["product_sales_brl"] * sales["rate"]
    sales["freight_usd"] = sales["freight_brl"] * sales["rate"]
    sales["total_usd"] = sales["total_brl"] * sales["rate"]

    # Save the reproducible, one-row-per-order result under data/processed/.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sales.to_csv(output_path, index=False)
    return sales


def main() -> None:
    """Run the pipeline from the command line using project-relative paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download-rates",
        action="store_true",
        help="Fetch and cache rates from Frankfurter; otherwise use the local cache.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="Project directory containing data/raw and data/processed.",
    )
    args = parser.parse_args()

    raw_dir = args.root / "data" / "raw" / "olist"
    output_path = (
        args.root
        / "data"
        / "processed"
        / "delivered_sales_with_exchange_rates.csv"
    )
    sales = build_delivered_sales(raw_dir, output_path, args.download_rates)
    print(f"Saved {len(sales):,} delivered orders to {output_path}")
    print(f"Missing exchange rates: {sales['rate'].isna().sum():,}")


if __name__ == "__main__":
    main()