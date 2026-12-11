"""Capture the public NAVEO catalog for a SPAR Gran Canaria store."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from collect_hiperdino import money

BASE = "https://www.spargrancanariaonline.es"
MENU = BASE + "/products"
API = BASE + "/api/graphql"
STORE = "e5d11f85-5e3a-4508-a58a-65001d12beb9"
HASH = "6f592f7bca292e25fef8065bf9e7adafb171fe19413540fe87a444594b5b2e0a"
CATEGORY_ID = r"[0-9]+(?:_[0-9]+)*"
LINK = re.compile(r'href="(/products/[^/"?]+/(' + CATEGORY_ID + r'))"')
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


CATEGORY_QUERY = """query CategoryDetails(
    $tree: String!
    $categoryId: String
    $directChildren: Boolean
    $levels: String = "1,2,3,4"
    $storeId: String!
    $pageSize: Int = 500
    $getParent: Boolean
    $promotedOnly: Boolean
  ) {
    categories(
      tree: $tree
      category_id: $categoryId
      direct_children: $directChildren
      levels: $levels
      store_id: $storeId
      page_size: $pageSize
      promoted_only: $promotedOnly
    ) {
      extId
      parentExtId
      name {
        ...NameFields
      }
      parentName {
        ...NameFields
      }
      level
      order
      path
      externalData {
        iconUrl
      }
    }
    category(category_id: $categoryId, store_id: $storeId, tree: $tree, get_parent: $getParent) {
      parentExtId
      parentName {
        ...NameFields
      }
      extId
      name {
        ...NameFields
      }
      level
    }
  }

fragment NameFields on LocaleField { es en }"""


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def get(url, timeout, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    with urlopen(Request(url, data=data, headers=headers), timeout=timeout) as response:
        return response.read().decode("utf-8")


def menu(store, timeout):
    html = get(MENU, timeout)
    match = NEXT_DATA.search(html)
    if not match:
        raise ValueError("Missing public menu data")
    props = json.loads(match[1])["props"]
    routes = {ident: link for link, ident in LINK.findall(html)}
    root = props["apolloState"]["ROOT_QUERY"]
    store_ref = root.get(f'store({{"id":"{store}"}})')
    postcode = None
    if store_ref:
        info = props["apolloState"][store_ref["__ref"]]
        if info.get("masterId") == store:
            postcode = info.get("postcode")

    operation = {
        "operationName": "CategoryDetails", "query": CATEGORY_QUERY,
        "variables": {"categoryId": "NAVEO", "directChildren": False,
                      "storeId": store, "tree": "NAVEO", "pageSize": 500},
    }
    envelope = json.loads(get(API, timeout, operation))
    if envelope.get("errors"):
        raise ValueError(f"GraphQL CategoryDetails: {envelope['errors']}")
    categories = envelope["data"]["categories"]
    if not isinstance(categories, list) or not 0 < len(categories) < 500:
        raise ValueError("Missing or potentially truncated NAVEO tree")
    nodes = {}
    for item in categories:
        ident = item["extId"]
        if not re.fullmatch(CATEGORY_ID, ident) or ident in nodes:
            raise ValueError(f"Invalid or duplicate category {ident}")
        path = item["path"].split("/")
        if (path[0] != "NAVEO" or path[-1] != ident or path[-2] != item["parentExtId"]
                or len(path) != item["level"] + 1):
            raise ValueError(f"Inconsistent NAVEO path for {ident}")
        nodes[ident] = {"route": routes.get(path[1], "/products"),
                        "name": item["name"]["es"], "parent": item["parentExtId"]}
    for ident, node in nodes.items():
        expected_parent = ident.rsplit("_", 1)[0] if "_" in ident else "NAVEO"
        if node["parent"] != expected_parent or (expected_parent != "NAVEO" and expected_parent not in nodes):
            raise ValueError(f"Missing or invalid parent for {ident}")
    if props.get("storeId") == store and set(routes) != {
        ident for ident, node in nodes.items() if node["parent"] == "NAVEO"
    }:
        raise ValueError("CategoryDetails roots differ from the HTML menu")
    return nodes, postcode


def parse_products(payload):
    envelopes = payload if isinstance(payload, list) else [payload]
    products = []
    for envelope in envelopes:
        if envelope.get("errors"):
            raise ValueError(f"GraphQL: {envelope['errors']}")
        data = envelope.get("data") or {}
        if "products" in data:
            products.append(data["products"])
    if len(products) != 1 or not isinstance(products[0], dict):
        raise ValueError("Missing or ambiguous ProductList response")
    return products[0]


def fetch_page(store, category, page, size, timeout):
    filters = {"category_path_ids": [category]} if category else {}
    operation = {
        "operationName": "ProductList",
        "variables": {"input": {
            "store_id": store, "language": "es", "tree": "NAVEO", "filters": filters,
            "meta": {"pagination": {"page": page, "page_size": size}},
        }},
        "extensions": {"persistedQuery": {"version": 1, "sha256Hash": HASH}},
    }
    return parse_products(json.loads(get(API, timeout, operation)))


def capture_category(category, store, checkpoint, size, timeout):
    path = checkpoint / f"{category or 'unfiltered'}.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "next": 1, "items": {}, "pages": 0, "total": None,
    }
    while (page := state["next"]) is not None:
        products = fetch_page(store, category, page, size, timeout)
        pagination = products["pagination"]
        total = pagination["totalCount"]
        next_page = pagination["nextPage"]
        items = products["items"]
        if (type(total) is not int or total < 0 or pagination["page"] != page
                or pagination["pageSize"] != size or not isinstance(items, list)
                or next_page not in (None, page + 1)
                or state["total"] not in (None, total)):
            raise ValueError(f"{category}: inconsistent pagination on page {page}")
        for item in items:
            ident = item["id"]
            if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,60}", ident):
                raise ValueError(f"{category}: invalid product ID")
            if ident in state["items"]:
                raise ValueError(f"{category}: repeated product {ident} on page {page}")
            state["items"][ident] = item
        expected = min(total, page * size)
        if len(state["items"]) != expected or (next_page is None) != (expected == total):
            raise ValueError(f"{category}: count mismatch on page {page}")
        state.update(next=next_page, total=total, pages=page)
        write_json(path, state)
    if len(state["items"]) != state["total"]:
        raise ValueError(f"{category}: incomplete checkpoint")
    print(f"{category}: {state['total']} productos en {state['pages']} páginas", flush=True)
    return state


def category_path(ident, nodes):
    names = []
    while ident != "NAVEO":
        node = nodes[ident]
        names.append(node["name"])
        ident = node["parent"]
    return names[::-1]


def image_url(item):
    candidates = []
    for media in item.get("media") or []:
        if not isinstance(media, dict) or media.get("mediaTypeCode") != "PICTURE":
            continue
        url = media.get("mediaStorageKey")
        width = media.get("mediaDimensionWidth")
        sequence = media.get("mediaSequence")
        if not isinstance(url, str) or type(width) is not int or width <= 0:
            continue
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != "image.api.tisaone.net":
            continue
        if not parts.path.startswith(("/api/product/", "/api/productimage/")):
            continue
        candidates.append((sequence if type(sequence) is int else 999, abs(width - 320), url))
    return min(candidates)[2] if candidates else None


def observation(item, matched, nodes, store, postcode, date):
    ident = item["id"]
    name = item["name"]["es"]
    barcode = item.get("gtin")
    if barcode is not None and not isinstance(barcode, str):
        raise ValueError(f"{ident}: expected a textual GTIN")
    if not isinstance(name, str) or not 0 < len(name.strip()) < 350:
        raise ValueError(f"{ident}: invalid name")
    category = max(matched, key=lambda value: (value.count("_"), value))
    price = money(item["prices"]["clicksUnitPrice"])
    return {
        "retailer": "spar-gc", "channel": "online", "island": "Gran Canaria",
        "postcode": postcode, "zone_id": store, "date": date, "sku": ident,
        "sku_kind": "retailer_sku", "product_id": ident, "external_id": item.get("extId"),
        "barcode": barcode, "name": name.strip(), "category_id": category,
        "category_ids": sorted(matched), "category": category_path(category, nodes),
        "price_eur": format(price, ".2f"), "image_url": image_url(item), "brand": (item.get("brand") or {}).get("es"),
        "offers": item.get("offers"), "availability_verified": False, "comparison_ready": False,
        "source_url": BASE + nodes[category]["route"],
    }


def run(args):
    date = args.date.isoformat()
    store = str(UUID(args.store_id))
    checkpoint_root = args.checkpoint / store / str(args.page_size)
    stamp = checkpoint_root / "active.json"
    if stamp.exists():
        session = json.loads(stamp.read_text(encoding="utf-8"))
    else:
        session = {"date": date, "id": uuid4().hex}
        write_json(stamp, session)
    date = session["date"]
    checkpoint = checkpoint_root / session["id"]
    nodes, listed_postcode = menu(store, args.timeout)
    postcode = args.postcode or listed_postcode
    if not postcode or not re.fullmatch(r"35[0-9]{3}", postcode):
        raise ValueError("No figura un código postal para la tienda. Indica --postcode si está verificado.")
    if "023" not in nodes:
        raise ValueError("The NAVEO menu has no Mascotas category")

    def capture(ident):
        return capture_category(ident, store, checkpoint, args.page_size, args.timeout)

    pets = capture("023")
    if args.pets_only:
        for item in pets["items"].values():
            observation(item, {"023"}, nodes, store, postcode, date)
        return
    print(f"{len(nodes)} categorías descubiertas", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        other = sorted(nodes.keys() - {"023"})
        products = {}
        memberships = {}
        counts = {}
        for ident, state in zip(["023", *other], [pets, *pool.map(capture, other)]):
            counts[ident] = state["total"]
            for product_id, item in state["items"].items():
                products.setdefault(product_id, item)
                memberships.setdefault(product_id, set()).add(ident)
    if not products:
        raise ValueError("No products in public category tree")
    rows = [observation(products[ident], memberships[ident], nodes, store, postcode, date)
            for ident in sorted(products)]
    unfiltered = capture(None)
    missing = unfiltered["items"].keys() - products.keys()
    extra = products.keys() - unfiltered["items"].keys()
    if missing or extra:
        raise ValueError(f"Store coverage mismatch: {len(missing)} IDs missing, {len(extra)} extra")
    report = {
        "categories_fetched": len(counts), "categories_discovered": len(nodes),
        "category_counts": counts, "unique_products": len(rows),
        "unfiltered_total": unfiltered["total"], "unfiltered_ids_match": True,
    }
    write_json(args.output, {
        "schema": 1, "source": "SPAR Gran Canaria public ProductList", "source_url": MENU,
        "postcode": postcode, "zone_id": store, "captured_on": date,
        "scope": "Árbol público NAVEO de la tienda configurada",
        "complete_catalogue": True, "publication_permission_verified": False,
        "report": report, "categories": nodes, "observations": rows,
    })
    stamp.unlink()
    print(f"{len(counts)} categorías completadas, {len(rows)} productos únicos", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store-id", default=STORE)
    parser.add_argument("--postcode", help="Código postal verificado para esta tienda")
    parser.add_argument("--checkpoint", type=Path, required=True, help="Directorio de la ejecución")
    parser.add_argument("--output", type=Path, default=Path("data/spar-gc-catalog.json"))
    parser.add_argument("--page-size", type=int, choices=range(1, 101), default=100, metavar="1-100")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=5, metavar="1-8")
    parser.add_argument("--timeout", type=float, default=25)
    parser.add_argument("--pets-only", action="store_true")
    try:
        local_zone = ZoneInfo("Atlantic/Canary")
    except ZoneInfoNotFoundError:
        local_zone = timezone.utc
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(local_zone).date())
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout debe ser positivo")
    if args.postcode and not re.fullmatch(r"35[0-9]{3}", args.postcode):
        parser.error("--postcode debe ser un código postal canario de cinco dígitos")
    run(args)


if __name__ == "__main__":
    main()
