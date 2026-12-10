"""Validate an authorised retailer's CSV without publishing unreviewed prices.
Usage: python scripts/import_retailer.py hiperdino path/to/catalog.csv
Input must be a supplier-provided or otherwise authorised export.
"""
import argparse
import csv
import datetime as dt
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from discover_prices import atomic

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"postcode", "zone_id", "observed_date", "sku", "name", "price_eur", "source_url"}
def normalize(row, retailer, today):
    if row["postcode"] != "35001":
        raise ValueError("unexpected postcode")
    date = dt.date.fromisoformat(row["observed_date"])
    if date > today:
        raise ValueError("future observation")
    if not all(row.get(k, "").strip() for k in ("zone_id", "sku", "name", "source_url")):
        raise ValueError("missing provenance")
    if not row["source_url"].startswith("https://"):
        raise ValueError("source URL must be HTTPS")
    try:
        price = Decimal(row["price_eur"])
        if not price.is_finite() or not (0 < price <= 10000):
            raise ValueError("invalid price")
        if price != price.quantize(Decimal("0.01")):
            raise ValueError("price must use euro cents")
    except InvalidOperation as exc:
        raise ValueError("invalid price") from exc
    barcode = row.get("barcode", "").strip()
    if barcode and not re.fullmatch(r"[0-9]{8}|[0-9]{12,14}", barcode):
        raise ValueError("invalid barcode format")
    return {"retailer": retailer, "channel": "online", "island": "Gran Canaria",
            "postcode": row["postcode"], "zone_id": row["zone_id"], "date": date.isoformat(),
            "sku": row["sku"], "name": row["name"], "barcode": barcode or None,
            "price_eur": str(price.quantize(Decimal("0.01"))),
            "source_url": row["source_url"], "currency": "EUR",
            "comparison_ready": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retailer")
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    cfg = json.loads((ROOT / "data/retailer-sources.json").read_text())
    source = next((s for s in cfg["sources"] if s["id"] == args.retailer), None)
    if not source or not source.get("enabled") or not source.get("permission_reference"):
        parser.error("Retailer disabled: document permission and enable explicitly before importing")
    today = dt.datetime.now(dt.timezone.utc).date()
    with args.csv_file.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not FIELDS <= set(reader.fieldnames or []):
            parser.error("CSV missing required fields: " + ", ".join(sorted(FIELDS)))
        records = [normalize(row, args.retailer, today) for row in reader]
    if not records:
        parser.error("empty catalog")
    if len({r["zone_id"] for r in records}) != 1:
        parser.error("mixed zones")
    keys = [(r["zone_id"], r["sku"], r["date"]) for r in records]
    if len(set(keys)) != len(keys):
        parser.error("duplicate observations")
    out = ROOT / "data" / "reference" / (args.retailer + "-catalog-review.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    atomic(out, {"permission_reference": source["permission_reference"], "review_required": True, "observations": records})
    print(f"{len(records)} staged observations, not published: {out}")

if __name__ == "__main__":
    main()
