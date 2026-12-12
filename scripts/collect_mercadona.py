#!/usr/bin/env python3
"""Mercadona catalogue snapshots using the unauthenticated shop interface.
No credentials, block bypass, retries or redirects. Scheduled public snapshots
are an explicit operator decision, not a claim of retailer permission.
"""
import argparse
import datetime as dt
import json
import re
import time
import urllib.request
from urllib.error import HTTPError, URLError
from pathlib import Path
from decimal import InvalidOperation
from normalize_mercadona import normalize, CP, WH, ZONES

BASE = "https://tienda.mercadona.es/api/"
MAX_CATEGORIES = 250
MAX_REQUESTS = 400

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, 'Unexpected redirect', headers, fp)

def bounded_request(call, limit=MAX_REQUESTS):
    count = 0
    def run(path, body=None):
        nonlocal count
        if count >= limit:
            raise ValueError('Daily request budget exceeded')
        count += 1
        return call(path, body)
    return run

def request(path, body=None):
    if body is not None:
        if path != 'postal-codes/actions/change-pc/' or body not in [{'new_postal_code': cp} for cp in (*ZONES, "38001")]:
            raise ValueError('Unexpected postcode operation')
    elif not re.fullmatch(r'categories/(?:[0-9]+/)?\?wh=[0-9]{4}', path) or path.split('=')[-1] not in ZONES.values():
        raise ValueError('Unexpected catalogue route')
    req = urllib.request.Request(BASE + path,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        method="PUT" if body is not None else "GET",
        headers={"Accept":"application/json","Content-Type":"application/json",
                 "User-Agent":"PapasOHipoteca/0.4 (local catalogue validation)"})
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(req, timeout=30) as response:
        if response.headers.get_content_type() != 'application/json':
            raise ValueError('Unexpected content type')
        raw = response.read(15_000_001)
        if len(raw) > 15_000_000:
            raise ValueError("Oversized response")
        return json.loads(raw), response.headers

def category_ids(tree):
    if not isinstance(tree.get("results"), list) or tree.get("next"):
        raise ValueError("Incomplete category tree")
    ids = set()
    for parent in tree["results"]:
        for node in parent.get("categories", []):
            if node.get("published") is True:
                ident = str(node["id"])
                if not re.fullmatch(r"[0-9]+", ident):
                    raise ValueError("Invalid category ID")
                ids.add(int(ident))
    if not 0 < len(ids) <= MAX_CATEGORIES:
        raise ValueError("Unexpected category count")
    return sorted(ids)

def products(node):
    if not isinstance(node, dict):
        raise ValueError("Invalid category response")
    for p in node.get("products", []):
        if p.get("published") is True:
            yield node, p
    for child in node.get("categories", []):
        yield from products(child)

def collect(call=request, pause=time.sleep, delay=2, postcode=CP):
    CP, WH = postcode, ZONES[postcode]
    _, headers = call("postal-codes/actions/change-pc/", {"new_postal_code":CP})
    if headers.get("x-customer-pc") != CP or headers.get("x-customer-wh") != WH:
        raise ValueError("Postcode/warehouse not confirmed")
    pause(delay)
    tree, _ = call("categories/?wh="+WH)
    ids = category_ids(tree)
    date = dt.datetime.now(dt.timezone.utc).date().isoformat()
    rows, skipped, completed, empty = {}, [], [], []
    for ident in ids:
        pause(delay)
        data, headers = call(f"categories/{ident}/?wh={WH}")
        if str(data.get("id")) != str(ident):
            raise ValueError("Category response mismatch")
        if headers.get("x-customer-wh") not in (None, WH):
            raise ValueError("Unexpected response warehouse")
        count = 0
        for node, p in products(data):
            try:
                category = {"name":data["name"], "categories":[{"name":node["name"],"products":[p]}]}
                row = normalize(category, CP, WH, date)["observations"][0]
                sku = row["sku"]
                previous = rows.get(sku)
                if previous and any(previous[k]!=row[k] for k in ("price_eur","reference_price_eur","unit_size","size_format","is_pack","selling_method")):
                    raise RuntimeError("Conflicting prices/formats for SKU "+sku)
                rows.setdefault(sku,row)
                count += 1
            except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
                skipped.append({"category_id":ident,"sku":str(p.get("id","")),"reason":type(exc).__name__})
        completed.append(ident)
        if not count:
            empty.append(ident)
        print(f"[{len(completed)}/{len(ids)}] category {ident}: {count} valid rows; {len(rows)} unique SKUs", flush=True)
    if not rows:
        raise ValueError("No valid products")
    return {"schema":1,"source":"Mercadona online category API","source_url":BASE+"categories/?wh="+WH,"postcode":CP,"warehouse":WH,
            "captured_on":date,"scope":"Todas las subcategorías publicadas solicitadas; cobertura según informe",
            "complete_catalogue":not skipped and not empty and len(completed)==len(ids),
            "date":date,"publication_authorized":False,
            "report":{"categories_discovered":len(ids),"categories_fetched":len(completed),
                      "categories_without_valid_products":empty,"unique_products":len(rows),
                      "rejected_rows":skipped,"all_categories_requested":len(completed)==len(ids)},
            "observations":list(rows.values())}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--postcode", choices=sorted(ZONES), action="append", help="Repeat for multiple confirmed areas; defaults to both")
    parser.add_argument("--authorized-access",action="store_true",help="Confirm automated access is permitted")
    parser.add_argument("--publication-reference",help="Reference documenting permission to publish; omit for private use")
    parser.add_argument("--scheduled-public-snapshot",action="store_true",help="Operator-approved public snapshot; retailer permission not asserted")
    parser.add_argument('--delay',type=float,default=3.0,help='Seconds between requests (minimum 2)')
    args = parser.parse_args()
    if not 2 <= args.delay <= 10:
        parser.error('Delay must be between 2 and 10 seconds')
    if args.scheduled_public_snapshot and args.publication_reference:
        parser.error("Choose either documented permission or operator-approved mode")
    if not (args.authorized_access or args.scheduled_public_snapshot):
        parser.error("Explicit operator approval required before automated acquisition")
    try:
        requested = list(dict.fromkeys(args.postcode or ZONES))
        call = bounded_request(request)
        captures = [collect(call=call, delay=args.delay, postcode=cp) for cp in requested]
        payload = captures[0]
        if len(captures) > 1:
            # Keep one representative price per SKU; newest first, then stable postal priority.
            by_sku = {}
            for capture in captures:
                for row in capture['observations']:
                    old = by_sku.get(row['sku'])
                    if old is None or row['date'] > old['date'] or (row['date'] == old['date'] and row['postcode'] < old['postcode']):
                        by_sku[row['sku']] = row
            payload = dict(payload, observations=list(by_sku.values()), zones=[{'postcode': c['postcode'], 'warehouse': c['warehouse']} for c in captures], scope='Unión de catálogos de Gran Canaria de las zonas indicadas', complete_catalogue=all(c['complete_catalogue'] for c in captures), zone_reports=[c['report'] for c in captures])
            payload['report'] = dict(payload['report'], unique_products=len(by_sku), categories_fetched=min(c['report']['categories_fetched'] for c in captures), rejected_rows=[r for c in captures for r in c['report']['rejected_rows']])
    except HTTPError as exc:
        print(f"Stopped: HTTP {exc.code}. Existing snapshot untouched.")
        raise SystemExit(73 if exc.code in (401, 403, 429, 451) else 1) from None
    except (URLError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"Stopped: {exc}. Existing snapshot untouched.") from None
    if args.publication_reference or args.scheduled_public_snapshot:
        from prepare_mercadona_snapshot import check_snapshot
        check_snapshot(payload)
        if set(requested) != set(ZONES):
            raise SystemExit('Public catalogue requires both confirmed zones')
        if any(c['report']['categories_fetched'] < 100 or c['report']['categories_without_valid_products'] for c in captures):
            raise SystemExit('Unexpected category coverage; public snapshot unchanged')
        if payload["report"]["categories_fetched"] < 100:
            raise SystemExit("Unexpectedly small category tree; public snapshot unchanged")
        if args.out.exists():
            prior = json.loads(args.out.read_text(encoding="utf-8-sig"))
            if len(payload["observations"]) < len(prior.get("observations", [])) * 0.8:
                raise SystemExit("Catalogue shrank by more than 20%; public snapshot unchanged")
        payload["publication_authorized"] = bool(args.publication_reference)
        payload["publication_permission_verified"] = False
        payload["publication_basis"] = "operator-approved independent non-commercial project"
        if args.publication_reference:
            payload["publication_permission_reference"] = args.publication_reference
        payload["image_attribution"] = "Mercadona; original image URLs only, no copies hosted by this project"
    args.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.out.with_suffix(args.out.suffix+".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(args.out)
    print(f"Saved {len(payload['observations'])} products; {len(payload['report']['rejected_rows'])} rejected rows. Public snapshot requested: {bool(args.publication_reference or args.scheduled_public_snapshot)}")

if __name__=="__main__":
    main()
