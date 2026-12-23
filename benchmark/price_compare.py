#!/usr/bin/env python3
"""Compares the monthly list prices of OddsSocket and Odds-API.io for the same
number of bookmakers, and lists The Odds API plans for reference.

Every price below was copied by hand from the provider's public pricing page on
the date shown next to it. Prices change: open the source pages, update the
constants and the dates, and run the script again.

Exchange rate: by default the European Central Bank reference rate of
21 December 2026 (the rate used on oddssocket.com). Use --live-fx to download
today's ECB rate instead.

Run:  python price_compare.py
      python price_compare.py --live-fx
Only the Python standard library is used.
"""
import argparse
import urllib.request
import xml.etree.ElementTree as ET

# --- OddsSocket, USD per month. Source: https://oddssocket.com/pricing/ (22 Dec 2026)
ODDSSOCKET = {
    "checked": "2026-12-22",
    "source": "https://oddssocket.com/pricing/",
    # bookmakers: (REST, WebSocket)
    "plans": {2: (59, 99), 5: (119, 199), 10: (219, 369), 15: (279, 459)},
    "free_plan": "Free: 2 bookmakers, REST, 100 requests a day",
    "trial": "3-day trial on paid plans",
    "pinnacle_addon_usd": 139,
}

# --- Odds-API.io, per month, in the currency its pricing page showed.
# Source: https://odds-api.io/pricing (23 Dec 2026). The page shows the currency
# of the visitor's location: pounds and, seen from Spain, euros.
ODDS_API_IO = {
    "checked": "2026-12-23",
    "source": "https://odds-api.io/pricing",
    "GBP": {2: (49, 98), 5: (99, 198), 10: (179, 358), 15: (229, 458)},
    "EUR": {2: (59, 118), 5: (115, 230), 10: (209, 418), 15: (265, 530)},
    "promo": ("Holiday offer seen on 23 Dec 2026: until 6 Jan 2027 its Solo, Starter, "
              "Growth and Pro plans include 2 extra bookmakers at the same price. "
              "This script compares standard pricing."),
}

# --- The Odds API, USD per month, credit-based plans (no WebSocket).
# Source: https://the-odds-api.com/ (22 Dec 2026)
THE_ODDS_API = {
    "checked": "2026-12-22",
    "source": "https://the-odds-api.com/",
    "plans": [("Starter", 0, "500 credits"), ("20K", 30, "20,000 credits"),
              ("100K", 59, "100,000 credits"), ("5M", 119, "5 million credits"),
              ("15M", 249, "15 million credits")],
}

# --- ECB reference rates, units of currency per 1 USD, 21 Dec 2026.
# Source: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html
FX = {"date": "2026-12-21", "GBP": 0.78213, "EUR": 0.93397}
ECB_XML = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"


def live_fx():
    """Today's ECB rates, converted to units per 1 USD."""
    req = urllib.request.Request(ECB_XML, headers={"User-Agent": "oddssocket-benchmark/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    per_eur, date = {}, None
    for el in root.iter():
        if el.get("time"):
            date = el.get("time")
        if el.get("currency"):
            per_eur[el.get("currency")] = float(el.get("rate"))
    usd = per_eur["USD"]
    return {"date": date, "GBP": per_eur["GBP"] / usd, "EUR": 1 / usd}


def to_usd(amount, cur, fx):
    return amount / fx[cur]


def main():
    ap = argparse.ArgumentParser(description="OddsSocket vs Odds-API.io list prices")
    ap.add_argument("--live-fx", action="store_true", help="use today's ECB rate")
    ap.add_argument("--currency", choices=["GBP", "EUR"], default="GBP",
                    help="Odds-API.io price list to compare (default GBP)")
    args = ap.parse_args()
    fx = live_fx() if args.live_fx else FX
    cur = args.currency
    sym = cur + " "
    rival = ODDS_API_IO[cur]

    print("Monthly list prices for the same number of bookmakers")
    print(f"OddsSocket: USD, {ODDSSOCKET['source']} (checked {ODDSSOCKET['checked']})")
    print(f"Odds-API.io: {cur}, {ODDS_API_IO['source']} (checked {ODDS_API_IO['checked']})")
    print(f"Exchange rate: ECB {fx['date']}, 1 USD = {fx[cur]:.5f} {cur}")
    print()
    for i, kind in enumerate(("REST", "WebSocket")):
        print(kind)
        print(f"{'Books':>5}  {'OddsSocket':>10}  {'Odds-API.io':>22}  {'Difference':>10}")
        for books, prices in ODDSSOCKET["plans"].items():
            ours = prices[i]
            theirs = rival[books][i]
            theirs_usd = to_usd(theirs, cur, fx)
            label = f"{sym}{theirs} (~${theirs_usd:,.0f})"
            print(f"{books:>5}  {'$' + format(ours, ','):>10}  {label:>22}  "
                  f"{'$' + format(round(theirs_usd - ours), ','):>10}")
        print()
    print("Difference = Odds-API.io in USD minus OddsSocket (positive: OddsSocket costs less).")
    print("Note: " + ODDS_API_IO["promo"])
    print()
    print(f"OddsSocket also: {ODDSSOCKET['free_plan']}; {ODDSSOCKET['trial']}; "
          f"Pinnacle add-on ${ODDSSOCKET['pinnacle_addon_usd']}/month.")
    print()
    print(f"The Odds API, USD per month ({THE_ODDS_API['source']}, checked {THE_ODDS_API['checked']}).")
    print("Plans are sold by request credits, not by number of bookmakers, so they are listed, not matched:")
    for name, price, credits in THE_ODDS_API["plans"]:
        print(f"  {name:<8} ${price:>4}  {credits}")


if __name__ == "__main__":
    main()
