#!/usr/bin/env python3
"""Import pricing data from CSV into the database."""

import sys
import os

# Ensure the project root is on the path so we can import core_lib and api models
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core_lib.pricing import load_pricing_csv, apply_pricing_to_models, find_pricing_csv
from core import settings


def main():
    print("=== OAM Pricing CSV Import ===")

    # 1️⃣ Resolve pricing CSV path
    try:
        csv_path = find_pricing_csv()
        print(f"Pricing CSV found at: {csv_path}")
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        print(
            "Set PRICE_ROOT_PATH env‑var or place pricing_static.csv in ./data/"
        )
        sys.exit(1)

    # 2️⃣ Load pricing data
    try:
        pricing = load_pricing_csv()
        print(f"Loaded {len(pricing)} item(s) from pricing CSV.")
    except Exception as e:
        print(f"ERROR loading pricing CSV: {e}")
        sys.exit(1)

    # 3️⃣ Ask user if they want to apply to the database
    apply = (
        input("Apply pricing to database now? [y/N]: ").strip().lower()
        in {"y", "yes", "true", "1"}
    )

    if not apply:
        print("Aborted. No changes written to database.")
        sys.exit(0)

    # 4️⃣ Apply pricing to models
    try:
        apply_pricing_to_models(pricing)
        print("Pricing successfully applied to all model tables (Vessel, WarehouseItem, Blueprint).")
    except Exception as e:
        print(f"ERROR applying pricing to models: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()