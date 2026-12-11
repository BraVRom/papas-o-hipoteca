#!/usr/bin/env python3
"""At most one scheduled refresh per UTC day; stop after a block."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
from refresh_mercadona_daily import read_state, write_state

ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/"data/hiperdino-refresh-status.json"
CATALOG=ROOT/"data/hiperdino-catalog.json"

def refresh(state_path=STATE,catalog_path=CATALOG,run=subprocess.run,today=None):
    today=today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    state=read_state(state_path)
    if state.get("blocked"):
        print("Paused after access restriction; no requests made.")
        return "blocked"
    if state.get("last_attempt")==today:
        print("Daily attempt already made; no requests made.")
        return "already_attempted"
    if catalog_path.exists():
        prior=json.loads(catalog_path.read_text(encoding="utf-8"))
        if prior.get("captured_on")==today:
            state.update(last_attempt=today,last_success=today,outcome="existing_capture",permission_verified=False)
            write_state(state_path,state)
            return "existing_capture"
    state.update(last_attempt=today,outcome="started",permission_verified=False)
    write_state(state_path,state)
    try:
        result=run([sys.executable,str(ROOT/"scripts/collect_hiperdino.py"),
                    "--scheduled-public-snapshot","--all","--out",str(catalog_path)],timeout=35*60)
        code=result.returncode
    except subprocess.TimeoutExpired:
        code=124
    if code==0:
        state.update(outcome="success",last_success=today,blocked=False)
    elif code==73:
        state.update(outcome="blocked",blocked=True)
    else:
        state.update(outcome="failed")
    state["exit_code"]=code
    write_state(state_path,state)
    print("HiperDino refresh: "+state["outcome"])
    return state["outcome"]

if __name__=="__main__":
    refresh()
