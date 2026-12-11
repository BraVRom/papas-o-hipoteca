#!/usr/bin/env python3
"""One daily operator-approved refresh; no repeated attempts after a block."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data/mercadona-refresh-status.json"
CATALOG = ROOT / "data/mercadona-catalog.json"

def read_state(path):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

def write_state(path, state):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    tmp.replace(path)

def refresh(state_path=STATE, catalog_path=CATALOG, run=subprocess.run, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    state = read_state(state_path)
    if state.get("blocked"):
        print("Paused after access restriction; no requests made.")
        return "blocked"
    if state.get("last_attempt") == today:
        print("Daily attempt already made; no requests made.")
        return "already_attempted"
    state.update(last_attempt=today, outcome="started", permission_verified=False)
    write_state(state_path, state)
    result = run([sys.executable, str(ROOT/"scripts/collect_mercadona.py"),
                  "--scheduled-public-snapshot", "--delay", "3", "--out", str(catalog_path)])
    if result.returncode == 0:
        state.update(outcome="success", last_success=today, blocked=False)
    elif result.returncode == 73:
        state.update(outcome="blocked", blocked=True)
    else:
        state.update(outcome="failed")
    state["exit_code"] = result.returncode
    write_state(state_path, state)
    print("Mercadona refresh: " + state["outcome"])
    return state["outcome"]

if __name__ == "__main__":
    refresh()
