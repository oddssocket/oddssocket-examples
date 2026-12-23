#!/usr/bin/env python3
"""Counts OddsSocket bookmakers by country from the public catalog.

Data: GET https://api.oddssocket.com/v1/books (no API key needed).
Each bookmaker lists the ISO country codes it is licensed or offered in.
An empty list means an international bookmaker.

Run:  python coverage_by_country.py            (table)
      python coverage_by_country.py --json     (machine-readable)
Only the Python standard library is used.
"""
import argparse
import collections
import datetime
import json
import urllib.request

URL = "https://api.oddssocket.com/v1/books"


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "oddssocket-benchmark/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    ap.add_argument("--all-status", action="store_true",
                    help="count every listed bookmaker, not only status ready or syncing")
    args = ap.parse_args()

    data = fetch()
    books = data["books"]
    if not args.all_status:
        books = [b for b in books if b.get("status") in ("ready", "syncing")]

    by_country = collections.Counter()
    international = 0
    for b in books:
        codes = [c.upper() for c in b.get("countries") or []]
        if not codes:
            international += 1
        for c in codes:
            by_country[c] += 1

    result = {
        "checked_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "source": URL,
        "listed_by_api": data.get("count", len(data["books"])),
        "counted": len(books),
        "pinnacle_listed": any(b["id"] == "pinnacle" for b in books),
        "international": international,
        "countries": len(by_country),
        "by_country": dict(sorted(by_country.items(), key=lambda kv: (-kv[1], kv[0]))),
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print(f"OddsSocket bookmaker coverage, checked {result['checked_utc']} UTC")
    print(f"Source: {URL}")
    print(f"Bookmakers listed by the API: {result['listed_by_api']}")
    print(f"Counted (status ready or syncing): {result['counted']}"
          + ("  (includes Pinnacle, sold as an add-on)" if result["pinnacle_listed"] else ""))
    print(f"International (no country code): {international}")
    print(f"Countries with at least one bookmaker: {result['countries']}")
    print()
    print(f"{'Country':<8}{'Bookmakers':>11}")
    for code, n in result["by_country"].items():
        print(f"{code:<8}{n:>11}")


if __name__ == "__main__":
    main()
