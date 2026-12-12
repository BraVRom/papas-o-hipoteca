"""Refresh the Santa Cruz de Tenerife catalogue using the confirmed store."""
import re
from urllib.error import HTTPError

from collect_mercadona import bounded_request, collect, request
from normalize_mercadona import ZONES
from refresh_mercadona_daily import ROOT, STATE, read_state, write_state

POSTCODE = "38001"
CATALOG = ROOT / "data/mercadona-tenerife-catalog.json"


def refresh():
    state = read_state(STATE)
    if state.get("blocked") or state.get("tenerife_blocked"):
        return
    call = bounded_request(request)
    try:
        path = "postal-codes/actions/change-pc/"
        selection = call(path, {"new_postal_code": POSTCODE})
        headers = selection[1]
        warehouse = headers.get("x-customer-wh", "")
        if headers.get("x-customer-pc") != POSTCODE or not re.fullmatch("[0-9]{4}", warehouse):
            raise ValueError("Tenerife store was not confirmed")
        if warehouse in ZONES.values():
            raise ValueError("Unexpected overlap with Gran Canaria")
        ZONES[POSTCODE] = warehouse

        def confirmed_request(route, body=None):
            if route == path and body == {"new_postal_code": POSTCODE}:
                return selection
            return call(route, body)

        snapshot = collect(call=confirmed_request, postcode=POSTCODE, delay=1)
        snapshot["scope"] = "Santa Cruz de Tenerife · CP 38001"
        write_state(CATALOG, snapshot)
    except HTTPError as exc:
        if exc.code in (401, 403, 429):
            state["tenerife_blocked"] = True
            write_state(STATE, state)
        raise
    finally:
        ZONES.pop(POSTCODE, None)


if __name__ == "__main__":
    refresh()
