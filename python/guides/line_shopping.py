"""Compare the same match at several bookmakers and find the best price.

Your key must include every bookmaker you list. Needs pandas.

Run:   python line_shopping.py bet365 bwin
Guide: https://oddssocket.com/guides/line-shopping-python/
"""
import sys

import pandas as pd

from common import match_key, odds, prices

BOOKS = sys.argv[1:] or ["bet365", "bwin"]

rows = []
for book in BOOKS:
    for event in odds(book, "soccer", live=False):
        for outcome, price in prices(event).items():
            rows.append({
                "match": event["home"] + " v " + event["away"],
                "start": event["start"][:16],
                "key": str(match_key(event)),
                "outcome": outcome,
                "book": book,
                "odds": price,
            })

if not rows:
    sys.exit("No prices came back. Check the bookmaker ids and what your key includes.")

df = pd.DataFrame(rows)
table = df.pivot_table(index=["key", "start", "match", "outcome"],
                       columns="book", values="odds")
have = [b for b in BOOKS if b in table.columns]
table["best"] = table[have].max(axis=1)
table["at"] = table[have].idxmax(axis=1)
both = table.dropna(subset=have)          # matches priced at every bookmaker
pd.set_option("display.width", 200, "display.max_columns", None)
print(both.reset_index(level="key", drop=True).head(12))
print(table.index.get_level_values("key").nunique(), "matches,",
      both.index.get_level_values("key").nunique(), "at every bookmaker")


def margin(prices_):
    """Bookmaker margin of one match: the sum of 1/price, minus 1."""
    return (1 / prices_).sum() - 1


# Only matches where every outcome has a price at the first bookmaker.
full = table.reset_index().dropna(subset=[have[0]])
per_match = full.groupby("key")
print("one bookmaker:", round(per_match[have[0]].apply(margin).mean() * 100, 2), "%")
print("best of all:  ", round(per_match["best"].apply(margin).mean() * 100, 2), "%")
