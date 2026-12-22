"""Scan soccer matches for arbitrage across the bookmakers of your key.

Takes the best price for home, draw and away. When the sum of 1/price is
under 1, backing all three locks in a profit. Bookmakers that share the same
odds are counted once, because they can never disagree with each other.

Run:   python arbitrage_scanner.py bet365 bwin william-hill
Guide: https://oddssocket.com/guides/arbitrage-scanner-python/
"""
import sys
from collections import defaultdict

import requests

from common import API, match_key, odds, prices

wanted = sys.argv[1:] or ["bet365", "bwin", "william-hill"]

# /v1/books needs no key. odds_group is the same for bookmakers with the same prices.
all_books = requests.get(API + "/v1/books", timeout=30).json()["books"]
group = {b["id"]: b["odds_group"] for b in all_books}

seen, BOOKS = set(), []
for b in wanted:
    if b not in group:
        sys.exit(f"Unknown bookmaker id: {b}. The list: https://oddssocket.com/bookmakers/")
    if group[b] not in seen:
        seen.add(group[b])
        BOOKS.append(b)

best = defaultdict(dict)     # match -> outcome -> (price, bookmaker)
names = {}

for book in BOOKS:
    for event in odds(book, "soccer", live=False):
        k = match_key(event)
        names[k] = event["home"] + " v " + event["away"]
        for outcome, price in prices(event).items():
            if price > best[k].get(outcome, (0, ""))[0]:
                best[k][outcome] = (price, book)

TOTAL = 100
found = 0
for k, line in best.items():
    if len(line) < 3:
        continue                              # need home, draw and away
    s = sum(1 / price for price, _ in line.values())
    if s < 1:
        found += 1
        print(names[k], "profit", round((1 / s - 1) * 100, 2), "%")
        for outcome, (price, book) in line.items():
            print("  ", outcome, price, book, "stake", round(TOTAL / (price * s), 2))

print(len(best), "matches checked at", ", ".join(BOOKS), "|", found, "arbitrage found")
