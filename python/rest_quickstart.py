"""OddsSocket REST quickstart.

1. Lists the bookmakers (no key needed).
2. Shows what your key includes.
3. Reads the odds of one bookmaker, page by page, and prints the match winner prices.

Run:  ODDSSOCKET_KEY=os_live_... python rest_quickstart.py pinnacle soccer
Docs: https://oddssocket.com/docs/rest/
"""
import os
import sys
import time

import requests

BASE = "https://api.oddssocket.com"
KEY = os.environ.get("ODDSSOCKET_KEY", "")


def get(path, **params):
    """GET with the key in the x-api-key header. Waits and retries once on 429."""
    headers = {"x-api-key": KEY} if KEY else {}
    for attempt in range(2):
        r = requests.get(BASE + path, params=params, headers=headers, timeout=20)
        if r.status_code == 429 and attempt == 0:
            time.sleep(float(r.headers.get("retry-after", "1")))
            continue
        break
    if not r.ok:
        # Every error has the same shape: {"error": {"code": "...", "message": "..."}}
        try:
            err = r.json()["error"]
            sys.exit(f"HTTP {r.status_code} {err['code']}: {err['message']}")
        except (ValueError, KeyError):
            sys.exit(f"HTTP {r.status_code}: {r.text[:200]}")
    return r.json()


def main():
    book = sys.argv[1] if len(sys.argv) > 1 else "pinnacle"
    sport = sys.argv[2] if len(sys.argv) > 2 else "soccer"

    books = get("/v1/books")
    ready = [b for b in books["books"] if b["status"] == "ready"]
    print(f"{books['count']} bookmakers, {len(ready)} ready now")

    if not KEY:
        sys.exit("Set ODDSSOCKET_KEY to read odds. A free key: https://oddssocket.com/get-key/")

    me = get("/v1/me")
    print("Your key includes:", me["books"], "| requests per second:", me["rps"])

    cursor, pages = None, 0
    while pages < 3:  # three pages are enough for a demo
        params = {"book": book, "sport": sport, "limit": 50}
        if cursor:
            params["cursor"] = cursor
        page = get("/v1/odds", **params)
        for event in page["events"]:
            # Specials ("Both teams to score?", outrights) carry a `special` field and no teams.
            if event.get("special") or not event.get("home") or not event.get("away"):
                continue
            for market in event["markets"]:
                if market["type"] in ("moneyline", "moneyline_3way") and market["period"] == "game" and market["active"]:
                    prices = "  ".join(f"{s['outcome']} {s['odds']}" for s in market["selections"])
                    print(f"{event['home']} v {event['away']}: {prices}")
        cursor, pages = page["next_cursor"], pages + 1
        if cursor is None:
            break


if __name__ == "__main__":
    main()
