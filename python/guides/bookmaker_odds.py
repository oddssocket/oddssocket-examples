"""Read the match winner prices of one bookmaker as plain data.

Works on the Free plan with a key that includes the bookmaker.

Run:   python bookmaker_odds.py bet365 soccer
Guide: https://oddssocket.com/guides/python-odds-api-tutorial/
"""
import sys

from common import odds, prices

book = sys.argv[1] if len(sys.argv) > 1 else "bet365"
sport = sys.argv[2] if len(sys.argv) > 2 else "soccer"

events = odds(book, sport, live=False)
print(len(events), "upcoming", sport, "matches at", book)

for event in events[:20]:
    line = prices(event)
    if line:
        print(event["start"][:16], event["home"], "v", event["away"], line)
