#!/usr/bin/env python3
"""Measures OddsSocket API response times from your own machine.

One run takes:
  - REST /health: 5 requests, each on a new connection (TLS included).
  - REST /v1/me with your API key: 3 requests.
  - WebSocket: time to the 'welcome' message, time from subscribing to one
    bookmaker (Pinnacle by default) to 'snapshot_end', and time from
    'snapshot_end' to the first 'delta' (limits: 15 s per message, 25 s per run).

Each run is appended as one JSON line to latency.ndjson. Run it on a schedule
(for example every 5 minutes for 24 hours), then summarise with --summary.

This is the response time of the API as a client sees it (network, TLS and
server). It is not the delay between a bookmaker changing a price and the API.

Setup: pip install websockets
       set ODDSSOCKET_KEY=your key   (Windows)   export ODDSSOCKET_KEY=...  (macOS/Linux)
Run:   python latency.py                  one run
       python latency.py --summary        median and p95 of the last 24 hours
The key is read from the environment and is never printed or saved.
"""
import argparse
import asyncio
import datetime
import json
import os
import time
import urllib.request

BASE = "https://api.oddssocket.com"
WS_URL = "wss://api.oddssocket.com/v1/stream"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "latency.ndjson")


def rest(path, key=None):
    headers = {"User-Agent": "oddssocket-benchmark/1", "Connection": "close"}
    if key:
        headers["x-api-key"] = key
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=headers), timeout=15) as r:
            r.read()
            ok = r.status == 200
    except Exception:
        ok = False
    return round((time.perf_counter() - t) * 1000, 1) if ok else None


async def ws(key, book):
    import websockets
    out = {"connect_welcome_ms": None, "snapshot_end_ms": None, "first_delta_ms": None, "error": None}
    t0 = time.perf_counter()
    try:
        async with websockets.connect(WS_URL, additional_headers={"x-api-key": key},
                                      open_timeout=15, max_size=64 * 1024 * 1024) as c:
            t_sub = None
            while time.perf_counter() - t0 < 25:
                m = json.loads(await asyncio.wait_for(c.recv(), 15))
                kind = m.get("type")
                if kind == "welcome":
                    out["connect_welcome_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                    await c.send(json.dumps({"type": "subscribe", "books": [book]}))
                    t_sub = time.perf_counter()
                elif kind == "snapshot_end":
                    out["snapshot_end_ms"] = round((time.perf_counter() - t_sub) * 1000, 1)
                    t_sub = time.perf_counter()
                elif kind == "delta" and out["snapshot_end_ms"] is not None:
                    out["first_delta_ms"] = round((time.perf_counter() - t_sub) * 1000, 1)
                    break
    except Exception as e:
        out["error"] = type(e).__name__
    return out


def run_once(key, book):
    row = {"t": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "book": book}
    row["rest_health_ms"] = [x for x in (rest("/health") for _ in range(5)) if x is not None]
    row["rest_me_ms"] = [x for x in (rest("/v1/me", key) for _ in range(3)) if x is not None]
    row["ws"] = asyncio.run(ws(key, book))
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row))


def q(values, pct):
    v = sorted(values)
    if not v:
        return None
    i = (len(v) - 1) * pct / 100
    lo = int(i)
    hi = min(lo + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (i - lo), 1)


def summary(hours):
    parse = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    rows = [json.loads(line) for line in open(OUT, encoding="utf-8") if line.strip()]
    rows = [r for r in rows if parse(r["t"]) >= since]
    if not rows:
        print(f"No runs in the last {hours} hours in {OUT}")
        return
    ok = [r["ws"] for r in rows if not r["ws"].get("error")]
    series = {
        "REST /health": [x for r in rows for x in r["rest_health_ms"]],
        "REST /v1/me (with key)": [x for r in rows for x in r["rest_me_ms"]],
        "WebSocket connect to welcome": [w["connect_welcome_ms"] for w in ok if w["connect_welcome_ms"] is not None],
        "WebSocket subscribe to snapshot_end": [w["snapshot_end_ms"] for w in ok if w["snapshot_end_ms"] is not None],
        "WebSocket snapshot_end to first delta": [w["first_delta_ms"] for w in ok if w["first_delta_ms"] is not None],
    }
    print(f"Runs: {len(rows)} from {rows[0]['t']} to {rows[-1]['t']} "
          f"({len(rows) - len(ok)} WebSocket runs with an error)")
    print(f"{'Measure':<40}{'Samples':>8}{'Median ms':>11}{'p95 ms':>9}")
    for name, v in series.items():
        print(f"{name:<40}{len(v):>8}{str(q(v, 50)):>11}{str(q(v, 95)):>9}")
    print("First delta depends on when the bookmaker next changes a price, so it is not a response time.")


def main():
    ap = argparse.ArgumentParser(description="OddsSocket API response times")
    ap.add_argument("--summary", action="store_true", help="summarise latency.ndjson instead of measuring")
    ap.add_argument("--hours", type=float, default=24, help="summary window in hours (default 24)")
    ap.add_argument("--book", default="pinnacle", help="bookmaker id to subscribe to (default pinnacle)")
    args = ap.parse_args()
    if args.summary:
        summary(args.hours)
        return
    key = os.environ.get("ODDSSOCKET_KEY")
    if not key:
        raise SystemExit("Set the ODDSSOCKET_KEY environment variable to your API key.")
    run_once(key, args.book)


if __name__ == "__main__":
    main()
