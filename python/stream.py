"""OddsSocket WebSocket client.

Connects, authenticates, subscribes, keeps a copy of every event in memory
and prints each price change. Reconnects with a growing wait.

Run:  ODDSSOCKET_KEY=os_live_... python stream.py pinnacle bet365
Docs: https://oddssocket.com/docs/websocket/
"""
import asyncio
import json
import os
import sys

import websockets

URL = "wss://api.oddssocket.com/v1/stream"
KEY = os.environ.get("ODDSSOCKET_KEY", "")

# state[book][event_id] = event, with event["markets"] as a dict by market id
# and market["selections"] as a dict by selection id.
state = {}


def index_event(event):
    markets = {}
    for m in event.get("markets", []):
        m = dict(m)
        m["selections"] = {s["id"]: s for s in m.get("selections", [])}
        markets[m["id"]] = m
    event = dict(event)
    event["markets"] = markets
    return event


def index_market(market):
    market = dict(market)
    market["selections"] = {s["id"]: s for s in market.get("selections", [])}
    return market


def apply_change(book, c):
    """Applies one entry of a delta. Operations on unknown events or markets are skipped."""
    events = state.setdefault(book, {})
    op = c["op"]
    if op == "event":
        events[c["event"]["id"]] = index_event(c["event"])
    elif op == "event_update":
        if c["id"] in events:
            events[c["id"]].update({k: v for k, v in c.items() if k not in ("op", "id")})
    elif op == "event_remove":
        events.pop(c["id"], None)
    else:
        event = events.get(c.get("event_id"))
        if event is None:
            return
        markets = event["markets"]
        if op == "market":
            markets[c["market"]["id"]] = index_market(c["market"])
        elif op == "market_update":
            if c["id"] in markets:
                markets[c["id"]].update({k: v for k, v in c.items() if k not in ("op", "event_id", "id")})
        elif op == "market_remove":
            markets.pop(c["id"], None)
        elif op == "odds":
            market = markets.get(c["market_id"])
            if market is None:
                return
            old = market["selections"].get(c["id"], {}).get("odds")
            fields = {k: v for k, v in c.items() if k not in ("op", "event_id", "market_id")}
            market["selections"].setdefault(c["id"], {}).update(fields)
            print(f"{book} | {event.get('home')} v {event.get('away')} | {market.get('type')} "
                  f"{c.get('outcome')}: {old} -> {c['odds']}")
        elif op == "selection_remove":
            market = markets.get(c["market_id"])
            if market:
                market["selections"].pop(c["id"], None)


async def run(books):
    wait = 1
    while True:
        try:
            # max_size=None: a snapshot piece can be larger than the default 1 MB limit.
            async with websockets.connect(URL, max_size=None) as ws:
                await ws.send(json.dumps({"type": "auth", "key": KEY}))
                await ws.send(json.dumps({"type": "subscribe", "books": books}))
                fresh = set()  # books whose new snapshot has started on this connection
                async for raw in ws:
                    msg = json.loads(raw)
                    kind = msg["type"]
                    if kind == "welcome":
                        wait = 1
                    elif kind == "subscribed":
                        print("subscribed:", msg["books"], "| denied:", msg.get("denied"), "| unknown:", msg.get("unknown"))
                    elif kind == "snapshot":
                        # A new snapshot replaces everything held for that bookmaker.
                        if msg["book"] not in fresh:
                            state[msg["book"]] = {}
                            fresh.add(msg["book"])
                        for event in msg["events"]:
                            state[msg["book"]][event["id"]] = index_event(event)
                    elif kind == "snapshot_end":
                        print(f"{msg['book']} is complete: {len(state.get(msg['book'], {}))} events")
                    elif kind == "delta":
                        for change in msg["changes"]:
                            apply_change(msg["book"], change)
                    elif kind == "status":
                        print(f"{msg['book']} is {msg['state']}")
                        if msg["state"] == "syncing":
                            fresh.discard(msg["book"])  # a new snapshot follows
                    elif kind == "error":
                        print("error:", msg.get("code"), msg.get("message"))
        except websockets.ConnectionClosed as e:
            code = e.rcvd.code if e.rcvd else None
            if code in (4001, 4003):  # wrong, switched off or expired key: retrying will not help
                sys.exit(f"closed with code {code}: check your key")
            print("connection lost:", e)
        except OSError as e:
            print("connection lost:", e)
        # No resume: after reconnecting you get a full snapshot again.
        print(f"reconnecting in {wait} s")
        await asyncio.sleep(wait)
        wait = min(wait * 2, 30)


if __name__ == "__main__":
    if not KEY:
        sys.exit("Set ODDSSOCKET_KEY. WebSocket needs a paid plan or a trial: https://oddssocket.com/pricing/")
    asyncio.run(run(sys.argv[1:] or ["pinnacle"]))
