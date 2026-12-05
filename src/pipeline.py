"""Backward-compatible entry point for the split pipeline modules.

New code should import from ``fetch_fx_rates`` or ``build_delivered_sales``.
This module keeps older notebook imports and ``python -m src.pipeline`` runs
working while the implementation lives in the focused modules.
"""

# Re-export the functions previously provided directly by this module.
from .build_delivered_sales import build_delivered_sales, main
from .fetch_fx_rates import load_exchange_rates

# Preserve the old command-line entry point for existing project instructions.
if __name__ == "__main__":
    main()