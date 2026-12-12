"""Normalise a captured Mercadona category JSON (no network or publication)."""
import argparse
import datetime as dt
import json
import re
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

CP, WH = "35001", "4701"
ZONES = {"35001": "4701", "35010": "3544"}

def decimal(value, optional=False):
    if optional and value is None:
        return None
    d = Decimal(str(value).strip())
    if not d.is_finite() or d <= 0:
        raise ValueError("Invalid positive decimal")
    return format(d, "f")

def clean_text(value):
    # Windows PowerShell 5.1 can decode UTF-8 incorrectly.
    if "Ã" in value or "Â" in value:
        try:
            return value.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    return value

def normalize(category, postcode, warehouse, observed_date):
    postcode, warehouse = str(postcode), str(warehouse)
    if ZONES.get(postcode) != warehouse:
        raise ValueError("Unexpected pilot area")
    date = dt.date.fromisoformat(observed_date)
    if date > dt.datetime.now(dt.timezone.utc).date():
        raise ValueError("Future capture")
    found = {}
    def walk(node, parents=()):
        if not isinstance(node, dict):
            raise ValueError("Invalid category")
        path = (*parents, clean_text(node["name"]))
        for p in node.get("products", []):
            if p.get("published") is not True:
                continue
            sku = str(p["id"])
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", sku):
                raise ValueError("Invalid SKU")
            info = p["price_instructions"]
            url = p["share_url"]
            u = urlparse(url)
            if u.scheme != "https" or u.netloc != "tienda.mercadona.es" or not u.path.startswith("/product/"+sku+"/"):
                raise ValueError("Unexpected product URL")
            image = p.get("thumbnail")
            if image:
                photo = urlparse(image)
                if photo.scheme != "https" or photo.netloc != "prod-mercadona.imgix.net" or not photo.path.startswith("/images/"):
                    image = None
            row = {
                "retailer": "mercadona", "channel": "online",
                "postcode": postcode, "zone_id": warehouse, "island": "Tenerife" if postcode == "38001" else "Gran Canaria",
                "date": date.isoformat(), "sku": sku,
                "name": clean_text(p["display_name"]), "category": list(path),
                "price_eur": decimal(info["unit_price"]),
                "reference_price_eur": decimal(info["reference_price"], True),
                "reference_format": info.get("reference_format"),
                "unit_size": decimal(info["unit_size"], True),
                "size_format": info.get("size_format"),
                "is_pack": info.get("is_pack"), "pack_size": decimal(info.get("pack_size"), True),
                "total_units": info.get("total_units"),
                "approx_size": info.get("approx_size"),
                "selling_method": info.get("selling_method"),
                "previous_price_eur": decimal(info.get("previous_unit_price"), True),
                "price_decreased": info.get("price_decreased"),
                "status": p.get("status"), "availability_verified": False,
                "unavailable_from": p.get("unavailable_from"),
                "unavailable_weekdays": p.get("unavailable_weekdays"),
                "source_url": url, "image_url": image, "barcode": None, "comparison_ready": False,
            }
            if sku in found:
                old = found[sku]
                if {k:v for k,v in old.items() if k != "category"} != {k:v for k,v in row.items() if k != "category"}:
                    raise ValueError("Conflicting duplicate SKU")
            else:
                found[sku] = row
        for child in node.get("categories", []):
            walk(child, path)
    walk(category)
    if not found:
        raise ValueError("No published products")
    return {"source": "Mercadona category response supplied by operator",
            "zone_evidence": "operator-attested postcode/warehouse mapping",
            "publication_authorized": False, "observations": list(found.values())}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--date", required=True)
    parser.add_argument("--postcode", required=True)
    parser.add_argument("--warehouse", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    payload = normalize(json.loads(args.input.read_text(encoding="utf-8-sig")), args.postcode, args.warehouse, args.date)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"{len(payload['observations'])} products; private review only")

if __name__ == "__main__":
    main()
