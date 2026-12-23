# Benchmark scripts

The scripts behind the numbers on [oddssocket.com/benchmark/](https://oddssocket.com/benchmark/) and [oddssocket.com/compare/](https://oddssocket.com/compare/). Run them yourself and compare with what the pages say.

They use only the Python standard library, except `latency.py`, which needs `websockets`.

| Script | What it checks | Needs a key |
|---|---|---|
| `coverage_by_country.py` | Bookmakers in the live catalog, by country, plus the international ones | No |
| `price_compare.py` | OddsSocket and Odds-API.io monthly list prices for the same number of bookmakers, converted at the ECB rate; The Odds API plans for reference | No |
| `latency.py` | REST and WebSocket response times from your machine, with a median and p95 summary | Yes |

## Coverage

```bash
python coverage_by_country.py          # table
python coverage_by_country.py --json   # JSON
```

It reads `https://api.oddssocket.com/v1/books`, the same public list the site is built from. A bookmaker with no country code counts as international. Pinnacle is in the list and is sold as an add-on.

## Prices

```bash
python price_compare.py                  # Odds-API.io in pounds, ECB rate of 21 Dec 2026
python price_compare.py --currency EUR   # Odds-API.io in euros (seen from Spain)
python price_compare.py --live-fx        # today's ECB rate
```

The prices are constants copied from each provider's public pricing page, with the date they were checked next to them:

- OddsSocket: [oddssocket.com/pricing](https://oddssocket.com/pricing/), 22 Dec 2026, USD.
- Odds-API.io: [odds-api.io/pricing](https://odds-api.io/pricing), 23 Dec 2026, in the currency the page showed (GBP, and EUR seen from Spain). Until 6 Jan 2027 its page shows a holiday offer of 2 extra bookmakers on the Solo, Starter, Growth and Pro plans at the same price. The script compares standard pricing.
- The Odds API: [the-odds-api.com](https://the-odds-api.com/), 22 Dec 2026, USD. Its plans are sold by request credits, so they are listed rather than matched by bookmaker count.

Prices change. Open the pages, update the constants and dates at the top of the script, and run it again.

## Latency

```bash
pip install websockets
export ODDSSOCKET_KEY=your_key        # Windows: set ODDSSOCKET_KEY=your_key
python latency.py                     # one run, appended to latency.ndjson
python latency.py --summary           # median and p95 of the last 24 hours
```

One run takes 5 requests to `/health` and 3 to `/v1/me`, each on a new connection with TLS, then opens the WebSocket and times:

- connect to `welcome`
- subscribe to one bookmaker (`--book`, default `pinnacle`) to `snapshot_end`
- `snapshot_end` to the first `delta`, which depends on when the bookmaker next changes a price

To get the 24-hour figures on the benchmark page, run it every 5 minutes for a day (cron, or Task Scheduler on Windows), then run `--summary`. Your results depend on where you run it from. The page's figures were measured from Spain.

This is the response time of the API as a client sees it: network, TLS and server. It is not the delay between a bookmaker changing a price and the API sending it.

The key is read from the environment and is never printed or saved. Subscribing to `pinnacle` needs the Pinnacle add-on; use `--book` with a bookmaker on your plan otherwise.
