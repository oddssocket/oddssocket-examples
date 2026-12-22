"""Find prices that beat the Pinnacle fair price by a margin you choose.

Needs a key with the Pinnacle add-on, which adds the `fair` field (the price
without margin) to every Pinnacle selection.

Run:   python value_bets_pinnacle.py bet365 bwin
Guide: https://oddssocket.com/guides/value-bets-pinnacle-fair-odds/
"""
import sys

from common import match_key, odds, prices

MIN_EDGE = 0.03
SOFT = sys.argv[1:] or ["bet365", "bwin", "william-hill"]


def fair_prices(event, mtype="moneyline_3way", period="game"):
    for m in event["markets"]:
        if m["type"] == mtype and m["period"] == period and m["active"]:
            return {s["outcome"]: s["fair"] for s in m["selections"] if "fair" in s}, m.get("max_stake")
    return {}, None


fair = {}
for event in odds("pinnacle", "soccer", live=False):
    line, limit = fair_prices(event)
    if line:
        fair[match_key(event)] = (line, limit)

for book in SOFT:
    for event in odds(book, "soccer", live=False):
        hit = fair.get(match_key(event))
        if not hit:
            continue
        line, limit = hit
        for outcome, price in prices(event).items():
            if outcome in line and price / line[outcome] - 1 >= MIN_EDGE:
                print(event["home"], "v", event["away"], "|", outcome,
                      "|", book, price, "| fair", line[outcome],
                      "| edge", round((price / line[outcome] - 1) * 100, 1), "%",
                      "| Pinnacle limit", limit)
