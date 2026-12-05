import csv
import os
from typing import Dict, Any, List, Optional
from . import consts


def find_pricing_csv() -> str:
    """Return path to pricing CSV, respecting PRICE_ROOT_PATH env-var."""
    csv_path = os.getenv("PRICE_ROOT_PATH") or os.path.join(
        str(consts.PROJECT_ROOT), "data", "pricing_static.csv"
    )
    if os.path.isfile(csv_path):
        return csv_path
    raise FileNotFoundError(f"Pricing CSV not found at {csv_path}")


def load_pricing_csv() -> Dict[str, Dict[str, Any]]:
    """Return {item_guid: {"price_uec_buy":..., "price_uec_sell":..., "pledge":...}}.

    CSV format: item_guid,price_uec_buy,price_uec_sell,pledge_usd
    """
    path = find_pricing_csv()
    result: Dict[str, Dict[str, Any]] = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(
            f,
            fieldnames=["item_guid", "price_uec_buy", "price_uec_sell", "pledge_usd"],
        )
        next(reader)  # skip header if present
        for row in reader:
            item_guid = row["item_guid"].strip()
            uec_buy = float(row["price_uec_buy"] or 0)
            uec_sell = float(row["price_uec_sell"] or 0)
            pledge = row.get("pledge_usd", "").strip() or None
            result[item_guid] = {
                "price_uec_buy": uec_buy,
                "price_uec_sell": uec_sell,
                "pledge": pledge,
            }
    return result


def validate_pledge_format(pledge: Optional[str]) -> bool:
    """Validate that a pledge string matches the expected format ($NNN.NN or NNN.NN)."""
    if pledge is None:
        return True  # None is acceptable (optional field)
    import re
    # Accept optional $ prefix, then digits with optional 1-2 decimal places
    pattern = r"^\$?\d+(\.\d{1,2})?$"
    return bool(re.match(pattern, pledge))


def apply_pricing_to_models(pricing: Dict[str, Dict[str, Any]]) -> None:
    """Update Vessel, WarehouseItem, Blueprint tables in the current SQLAlchemy session."""
    from api.models.vessel import Vessel
    from api.models.warehouse_item import WarehouseItem
    from api.models.blueprint import Blueprint
    from core.database import SessionLocal

    session = SessionLocal()
    try:
        for item_guid, price in pricing.items():
            # Vessel
            vessel = session.query(Vessel).filter(Vessel.item_guid == item_guid).first()
            if vessel:
                vessel.price_uec_buy = price["price_uec_buy"]
                vessel.price_uec_sell = price["price_uec_sell"]
                vessel.pledge = price["pledge"]

            # WarehouseItem
            wh = session.query(WarehouseItem).filter(WarehouseItem.item_guid == item_guid).first()
            if wh:
                wh.price_uec_buy = price["price_uec_buy"]
                wh.price_uec_sell = price["price_uec_sell"]

            # Blueprint
            bp = session.query(Blueprint).filter(Blueprint.item_guid == item_guid).first()
            if bp:
                bp.price_uec_buy = price["price_uec_buy"]
                bp.price_uec_sell = price["price_uec_sell"]
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()