"""Helpers shared by the guide scripts in this folder.

Reads the key from the ODDSSOCKET_KEY environment variable.
A free key: https://oddssocket.com/get-key/
"""
import os
import sys
import time

import requests

API = "https://api.oddssocket.com"
KEY = os.environ.get("ODDSSOCKET_KEY", "")


def odds(book, sport, live=None):
    """Every match of one bookmaker for one sport, page by page."""
    if not KEY:
        sys.exit("Set ODDSSOCKET_KEY first. A free key: https://oddssocket.com/get-key/")
    params = {"book": book, "sport": sport, "limit": 200}
    if live is not None:
        params["live"] = "true" if live else "false"
    events = []
    while True:
        r = requests.get(API + "/v1/odds", params=params,
                         headers={"x-api-key": KEY}, timeout=30)
        if r.status_code == 429:
            time.sleep(float(r.headers.get("retry-after", 1)))
            continue
        if not r.ok:
            # Every error has the same shape: {"error": {"code": "...", "message": "..."}}
            try:
                err = r.json()["error"]
                sys.exit(f"{book}: HTTP {r.status_code} {err['code']}: {err['message']}")
            except (ValueError, KeyError):
                sys.exit(f"{book}: HTTP {r.status_code}: {r.text[:200]}")
        data = r.json()
        # Specials and outrights carry a `special` field and no teams. Skip them.
        events += [e for e in data["events"]
                   if not e.get("special") and e.get("home") and e.get("away")]
        if not data["next_cursor"]:
            return events
        params["cursor"] = data["next_cursor"]


def prices(event, mtype="moneyline_3way", period="game"):
    """Outcome -> decimal price for one market of an event."""
    for m in event["markets"]:
        if m["type"] == mtype and m["period"] == period and m["active"]:
            return {s["outcome"]: s["odds"] for s in m["selections"]}
    return {}


def match_key(event):
    """The same match at two bookmakers: team names and start hour.
    Not every bookmaker sends ref, so names are the common ground."""
    return (event["home"].lower(), event["away"].lower(), event["start"][:13])
