# OddsSocket API examples

Working clients for the [OddsSocket](https://oddssocket.com) sports odds API: REST and WebSocket in Python and Node.js, plus the setup for the MCP server that lets an AI assistant read odds.

OddsSocket sends the current prices of 760+ bookmakers over REST and WebSocket. You choose the bookmakers, get a key, and read their events, markets and prices in one format. There is a [free plan](https://oddssocket.com/free-odds-api/) with two bookmakers over REST and no card.

| | |
| --- | --- |
| REST base address | `https://api.oddssocket.com` |
| WebSocket address | `wss://api.oddssocket.com/v1/stream` |
| MCP server | `https://api.oddssocket.com/mcp` |
| Authentication | `x-api-key` header |
| Python package | `pip install oddssocket` ([PyPI](https://pypi.org/project/oddssocket/)) |
| Docs | <https://oddssocket.com/docs/> |
| OpenAPI file | <https://oddssocket.com/openapi.json> |
| Full docs as one text file | <https://oddssocket.com/llms-full.txt> |

## Python package

If you only want odds in Python, the [`oddssocket`](https://pypi.org/project/oddssocket/) package does the HTTP part for you. It has no dependencies, follows `next_cursor`, waits and retries on a `429`, and has helpers to convert odds and remove the margin.

```bash
pip install oddssocket
```

```python
import os
import oddssocket

client = oddssocket.Client(os.environ["ODDSSOCKET_KEY"])
for event in client.odds("bet365", sport="soccer", live=False):
    print(event["home"], "v", event["away"], oddssocket.prices(event))
```

The scripts below use plain HTTP, so you can read every request they make.

## What is here

| File | What it does |
| --- | --- |
| [`python/rest_quickstart.py`](python/rest_quickstart.py) | Lists bookmakers, shows what your key includes, reads odds page by page. |
| [`python/stream.py`](python/stream.py) | WebSocket client: snapshot, live changes, state in memory, reconnect. |
| [`node/rest-quickstart.mjs`](node/rest-quickstart.mjs) | The REST quickstart for Node.js 18 or later, with no packages. |
| [`node/stream.mjs`](node/stream.mjs) | The WebSocket client for Node.js, using the `ws` package. |
| [`mcp/`](mcp/) | Connect Claude, Cursor or another MCP client to the odds. |

Scripts from the guides, in [`python/guides/`](python/guides/):

| File | What it does | Needs |
| --- | --- | --- |
| [`bookmaker_odds.py`](python/guides/bookmaker_odds.py) | Prints the match winner prices of one bookmaker, bet365 by default. | Free key |
| [`line_shopping.py`](python/guides/line_shopping.py) | Puts the same match at several bookmakers side by side and marks the best price. | Two bookmakers or more |
| [`arbitrage_scanner.py`](python/guides/arbitrage_scanner.py) | Looks for matches where the best prices add up to a sure profit. | Two bookmakers or more |
| [`value_bets_pinnacle.py`](python/guides/value_bets_pinnacle.py) | Lists prices that beat the Pinnacle fair price. | Pinnacle add-on |
| [`betting_math.py`](python/guides/betting_math.py) | Odds conversion, margin removal and Kelly stakes. | No key |

## Get a key

Create a key at <https://oddssocket.com/get-key/>. It starts with `os_live_` and is shown once, so store it then. The examples read it from the `ODDSSOCKET_KEY` environment variable. Keep it out of your code and out of git.

Listing the bookmakers needs no key, so you can try the API right now:

```bash
curl "https://api.oddssocket.com/v1/books"
```

## Python

```bash
cd python
pip install -r requirements.txt
export ODDSSOCKET_KEY=os_live_...

python rest_quickstart.py pinnacle soccer   # bookmaker id, sport
python stream.py pinnacle bet365            # one or more bookmaker ids

cd guides
python bookmaker_odds.py bet365 soccer      # works on the Free plan
python line_shopping.py bet365 bwin         # best price per outcome
python arbitrage_scanner.py bet365 bwin william-hill
python betting_math.py                      # no key needed
```

On Windows PowerShell, set the key with `$env:ODDSSOCKET_KEY = "os_live_..."`.

## Node.js

```bash
cd node
npm install
export ODDSSOCKET_KEY=os_live_...

node rest-quickstart.mjs pinnacle soccer
node stream.mjs pinnacle bet365
```

## REST in short

| Endpoint | Key | Returns |
| --- | --- | --- |
| `GET /v1/books` | No | Every bookmaker, with its id, countries and status. |
| `GET /v1/me` | Yes | What your key includes and its limits. |
| `GET /v1/events` | Yes | The events of one bookmaker, without markets. |
| `GET /v1/odds` | Yes | The events of one bookmaker, with markets and prices. |

```bash
curl -G "https://api.oddssocket.com/v1/odds" \
  -d book=pinnacle -d sport=soccer -d limit=50 \
  -H "x-api-key: $ODDSSOCKET_KEY"
```

Ask for one bookmaker at a time. `next_cursor` in the answer gives you the next page and is `null` on the last one. With `event_id`, `/v1/odds` returns that one event under `event` instead of a list. Full reference: <https://oddssocket.com/docs/rest/>.

## WebSocket in short

1. Connect to `wss://api.oddssocket.com/v1/stream` with the `x-api-key` header, or send `{"type":"auth","key":"..."}` as the first message.
2. Send `{"type":"subscribe","books":["pinnacle","bet365"]}`.
3. Receive `snapshot` messages, then `snapshot_end`: that bookmaker is complete.
4. Receive a `delta` for every change, with a list of operations to apply.

Rules both stream clients follow:

- A new snapshot for a bookmaker replaces everything held for it.
- Operations on unknown events or markets are skipped.
- After a drop, reconnect with a growing wait (1, 2, 4 seconds, up to 30) and subscribe again. There is no resume, so a full snapshot arrives.
- A key holds a fixed number of connections at once: 1 on Solo, more on bigger plans. One connection too many is refused with the error `too_many_connections` and close code 4029. The clients keep retrying, but retries do not fix it: close the other client first. Run one stream example at a time on a Solo key.

The WebSocket is part of the paid plans and their free trial. Full reference: <https://oddssocket.com/docs/websocket/>.

## Errors

Every REST error has the same shape:

```json
{ "error": { "code": "not_entitled", "message": "..." } }
```

`401 unauthorized` means the key is missing or wrong, `403 not_entitled` means your key does not include that bookmaker, and `429 rate_limited` comes with a `retry-after` header. All codes: <https://oddssocket.com/docs/errors-and-limits/>.

## Guides

- [How to get sports odds in Python](https://oddssocket.com/guides/python-odds-api-tutorial/)
- [How to stream live odds over WebSocket in Python](https://oddssocket.com/guides/live-odds-websocket-python/)
- [How to stream live odds over WebSocket in Node.js](https://oddssocket.com/guides/live-odds-websocket-nodejs/)
- [How to build a sports arbitrage scanner in Python](https://oddssocket.com/guides/arbitrage-scanner-python/)
- [How to compare odds across bookmakers in Python](https://oddssocket.com/guides/line-shopping-python/)
- [How to give Claude, ChatGPT or Cursor live sports odds](https://oddssocket.com/guides/odds-api-mcp-claude/)
- [All guides](https://oddssocket.com/guides/)

## Good to know

- The API serves current odds and live changes. It does not store past odds.
- Treat `type`, `period`, `outcome` and `sport` as open text. New values can appear.
- Bookmaker ids come from `/v1/books` and do not change. The list is also at <https://oddssocket.com/bookmakers/>.

## Help

Write to support@oddssocket.com or open an issue here. Service state: <https://oddssocket.com/status/>.

OddsSocket is an independent odds data provider and is not affiliated with any bookmaker. The code in this repository is under the MIT license.
