"""Opt-in ReefAPI Mercadona pilot. No public catalog or secrets written.

Requires REEF_API_KEY and REEF_PILOT_ENABLED=1. A manual private test only.
"""
import datetime as dt
import json
import os
import urllib.request
from urllib.error import HTTPError, URLError

BASE = "https://api.reefapi.com/mercadona/v1/"
CP = "35001"
QUERIES = ("leche", "arroz", "papas", "huevos", "aceite de oliva", "pasta", "lentejas", "pollo", "platanos", "pan")
MAX_CALLS = 11

def request(action, params, key):
    req = urllib.request.Request(BASE + action, data=json.dumps(params).encode(), headers={"x-api-key":key,"Content-Type":"application/json","Accept":"application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read(4_000_001)
    except HTTPError as exc:
        raise RuntimeError(f"ReefAPI HTTP {exc.code}; stopped, no retry") from None
    except URLError:
        raise RuntimeError("ReefAPI network error") from None
    if len(raw) > 4_000_000:
        raise ValueError("Response too large")
    obj = json.loads(raw)
    if obj.get("ok") is not True or not isinstance(obj.get("data"), dict):
        raise ValueError("Unexpected or unsuccessful envelope")
    return obj

def validate_search(obj, expected_warehouse):
    data = obj["data"]
    area = data.get("area")
    if not isinstance(area, dict) or str(area.get("warehouse")) != expected_warehouse:
        raise ValueError("Warehouse mismatch or absent")
    cp = area.get("postal_code")
    if cp is None or str(cp) != CP:
        raise ValueError("Postcode mismatch or absent")
    timestamp = obj.get("meta", {}).get("fetched_at")
    if not isinstance(timestamp, str):
        raise ValueError("Missing source timestamp")
    parsed = dt.datetime.fromisoformat(timestamp.replace("Z","+00:00"))
    if parsed.tzinfo is None or not dt.timedelta(0) <= dt.datetime.now(dt.timezone.utc)-parsed <= dt.timedelta(days=1):
        raise ValueError("Stale or future timestamp")
    rows = data.get("results")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Unexpected results shape")
    return rows

def pilot(key, call=request):
    # The documented warehouse is a hypothesis, never a fallback.
    lookup = call("warehouse/lookup", {"postal_code":CP}, key)
    data = lookup["data"]
    area = data.get("area", data)
    if data.get("delivers") is not True or str(area.get("warehouse")) != "4701" or str(area.get("postal_code", data.get("postal_code"))) != CP:
        raise ValueError("Delivery/warehouse not confirmed; inspect schema privately")
    total = 0
    skus = set()
    for query in QUERIES[:MAX_CALLS-1]:
        rows = validate_search(call("search", {"query":query,"postal_code":CP,"include_fallback_results":False},key), "4701")
        total += len(rows)
        skus.update(str(row["product_id"]) for row in rows if row.get("product_id"))
    # Counts only. Never log the full response or key in a public repo.
    return {"postcode":CP,"warehouse":"4701","query_count":len(QUERIES),"rows":total,"unique_product_ids":len(skus),"published":False}

if __name__ == "__main__":
    key = os.getenv("REEF_API_KEY")
    if os.getenv("REEF_PILOT_ENABLED") != "1" or not key:
        raise SystemExit("Pilot disabled: set REEF_PILOT_ENABLED=1 and REEF_API_KEY locally.")
    print(json.dumps(pilot(key), ensure_ascii=False))
