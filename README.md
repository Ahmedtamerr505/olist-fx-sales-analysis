# Olist E-commerce Sales and Exchange Rates

## Project question

How do delivered Olist order values expressed in USD differ from their BRL values
when each order is converted using the latest available BRL/USD rate on or before
its purchase date?

## Data sources and provenance

- Olist Brazilian E-Commerce Public Dataset: download the original archive from
  [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Extract
  the CSV files without editing them into `data/raw/`. The project copy includes
  the original CSVs there for teammates. The Kaggle listing specifies
  **CC BY-NC-SA 4.0**; attribution, non-commercial use, and share-alike terms
  apply when sharing the dataset.
- BRL/USD historical rates: [Frankfurter API v2](https://www.frankfurter.dev/),
  queried by date range with BRL as the base and USD as the quote. The default
  endpoint returns Frankfurter's blended reference rates rather than ECB-only
  observations. Frankfurter's FAQ states that use is free, caching is allowed,
  and attribution is appreciated but not required; cite “Exchange rates:
  Frankfurter (frankfurter.dev)” in the report. Provider-specific routes have
  separate provider terms. The API response is cached at
  `data/raw/brl_usd_rates.json` so subsequent runs do not repeat the request.

The original Olist files stay unchanged. FX retrieval, shared settings, and sales
aggregation are separated into `src/fetch_fx_rates.py`, `src/config.py`, and
`src/build_delivered_sales.py`.

`config.py` defines shared project paths and API settings. `fetch_fx_rates.py`
loads the local rate cache or fetches and validates the requested date range.
`build_delivered_sales.py` aggregates item rows, keeps delivered orders, matches
each order to its latest prior FX rate, converts BRL totals to USD, and writes
the processed CSV. `pipeline.py` re-exports the public functions for older code.

## Project layout

```text
data/
  raw/
    olist/                         Original, extracted Olist CSV files
    brl_usd_rates.json              Cached Frankfurter API response
  processed/
    delivered_sales_with_exchange_rates.csv
notebooks/
  01_fx_and_delivered_sales_pipeline.ipynb
src/
  config.py
  fetch_fx_rates.py
  build_delivered_sales.py
  pipeline.py
requirements.txt
```

## Setup and run

Use the project root as the working directory. The supplied project folder
contains the Olist CSVs in `data/raw/olist/` and the cached exchange rates in
`data/raw/brl_usd_rates.json`. If either input is absent after cloning, restore
it from the project archive or follow the source instructions above. Install
dependencies in a project-local environment:

```bash
python -m venv .venv
```

On Windows, install the dependencies and register the notebook kernel with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name olist-fx-sales-analysis --display-name "Python (olist-fx-sales-analysis)"
```

On the first run, while online, fetch and save rates for the Olist date window:

```bash
python -m src.build_delivered_sales --download-rates
```

Later runs use the local rate cache and do not call the API:

```bash
python -m src.build_delivered_sales
```

`python -m src.pipeline` remains available as a compatibility command for
existing notebook imports and earlier run instructions.

In VS Code, open the project root, choose the **Python (olist-fx-sales-analysis)**
kernel in the notebook's kernel picker, then select **Run All**. The kernel
environment includes the analysis, plotting, and notebook packages used by the
root `notebook.ipynb`; paths are relative to the project root. For Google
Colab, upload the project `data/` directory into the session; do not mount a
personal Google Drive path.

## Pipeline contract for teammates

- The pipeline reads orders and order items from `data/raw/olist/` and rates
  from `data/raw/brl_usd_rates.json`.
- Items are aggregated to one row per `order_id` before joining orders. The
  join validates one-to-one order-level cardinality.
- Only orders whose status is `delivered` are included. Each order uses the
  latest rate dated on or before `purchase_date` (weekends therefore use the
  preceding available business-day rate).
- The output has one row per matched delivered order and is written to
  `data/processed/delivered_sales_with_exchange_rates.csv`.
- To avoid row multiplication, teammates should check row counts and
  `order_id` uniqueness after any order-level join. Item- or payment-level
  analyses may intentionally have multiple rows per order and should say so.

## AI-use record

AI-assisted code in this project must be identified in the relevant code and
recorded in the final report's AI-Use Log with the tool, task, edits made, and
how the result was verified. Team members must review and understand code
before submission.