"""Validate an operator's captured catalogue and create a private no-import HTML preview.

Publication is a separate, explicit operation requiring a documented permission reference.
No network requests are made by this script.
"""
import argparse
import datetime as dt
import json
import re
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ZONES = {"35001": "4701", "35010": "3544"}

def check_snapshot(data):
    if data.get("schema") != 1:
        raise ValueError("Unsupported schema")
    rows = data.get("observations")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 30000:
        raise ValueError("Unexpected product count")
    ids = set()
    for r in rows:
        sku = r.get("sku")
        if not isinstance(sku, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", sku) or sku in ids:
            raise ValueError("Invalid or duplicate SKU: " + str(sku))
        ids.add(sku)
        if r.get("retailer") != "mercadona" or r.get("channel") != "online" or r.get("island") != "Gran Canaria" or ZONES.get(r.get("postcode")) != r.get("zone_id"):
            raise ValueError("Unexpected geography: " + sku)
        if dt.date.fromisoformat(r["date"]) > dt.datetime.now(dt.timezone.utc).date():
            raise ValueError("Future observation: " + sku)
        if not isinstance(r.get("name"), str) or not r["name"].strip() or not isinstance(r.get("category"), list) or not r["category"] or not all(isinstance(s, str) and s.strip() for s in r["category"]):
            raise ValueError("Invalid name or category: " + sku)
        p = Decimal(r["price_eur"])
        if not p.is_finite() or not 0 < p <= 10000 or p != p.quantize(Decimal("0.01")):
            raise ValueError("Invalid price: " + sku)
        u = urlparse(r["source_url"])
        if u.scheme != "https" or u.netloc != "tienda.mercadona.es" or not u.path.startswith("/product/"+sku+"/"):
            raise ValueError("Invalid product URL: " + sku)
        if r.get("image_url"):
            u = urlparse(r["image_url"])
            if u.scheme != "https" or u.netloc != "prod-mercadona.imgix.net" or not u.path.startswith("/images/"):
                raise ValueError("Invalid image URL: " + sku)
    report = data.get("report", {})
    if report.get("unique_products") != len(rows):
        raise ValueError("Report/product count mismatch")
    if not report.get("all_categories_requested") or report.get("categories_fetched") != report.get("categories_discovered"):
        raise ValueError("Incomplete category traversal")
    return data

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)

def preview(data, template):
    marker = "<script>\n'use strict';"
    if marker not in template or "private-mercadona-snapshot" not in template:
        raise ValueError("Update the project homepage first")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template.replace(marker, '<script id="private-mercadona-snapshot" type="application/json">'+payload+'</script>\n'+marker, 1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--preview", type=Path, default=ROOT.parent/"papas-mercadona-local.html")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--permission-reference")
    args = parser.parse_args()
    data = check_snapshot(json.loads(args.input.read_text(encoding="utf-8-sig")))
    if args.publish:
        if not args.permission_reference or not args.permission_reference.strip():
            parser.error("A documented third-party permission reference is required for publication")
        data = dict(data, publication_authorized=True, publication_permission_reference=args.permission_reference.strip())
        out = ROOT/"data/mercadona-catalog.json"
        if out.exists():
            prior = json.loads(out.read_text(encoding="utf-8-sig"))
            if len(data["observations"]) < len(prior.get("observations", []))*0.8:
                parser.error("Snapshot would shrink existing catalogue by more than 20%")
        atomic(out, json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        print(f"Prepared {len(data['observations'])} references for authorized publication at {out}")
    else:
        if args.preview.resolve().is_relative_to(ROOT.resolve()):
            parser.error("Private preview must stay outside the Git repository")
        atomic(args.preview, preview(data, (ROOT/"index.html").read_text(encoding="utf-8")))
        print(f"Private preview: {args.preview} ({len(data['observations'])} products; no import needed)")

if __name__ == "__main__":
    main()
