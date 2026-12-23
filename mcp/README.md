# OddsSocket MCP server

An AI assistant can read odds through the OddsSocket MCP server. It is a remote server, so there is nothing to install.

```
https://api.oddssocket.com/mcp
```

In Claude Code it takes one command:

```bash
claude mcp add --transport http oddssocket https://api.oddssocket.com/mcp --header "Authorization: Bearer YOUR_KEY"
```

It has eight tools and all of them only read. It cannot place bets or change your account.

| Tool | What it does | Key |
| --- | --- | --- |
| `list_books` | Lists bookmakers with their status and event counts. Filters: `search`, `country`, `only_ready`, `mine`, `limit`, `offset`. | Not needed |
| `list_sports` | Lists the sports covered now, with live and pre-match event counts. | Not needed |
| `list_events` | Lists the events one bookmaker offers, without odds. Needs `book`. Filters: `sport`, `live`, `search`, `limit`, `cursor`. | Needed |
| `search_events` | Finds events by team or league text and/or sport across the bookmakers in your key, each match once with the bookmakers that offer it. Filters: `query`, `sport`, `live`, `books`, `limit`. | Needed |
| `get_odds` | Reads the current markets and decimal odds of one event at one bookmaker. Needs `book` and `event_id`. Filters: `market_types`, `period`, `max_markets`. | Needed |
| `compare_odds` | For one event and one market, the odds of every bookmaker in your key and the best price per outcome. Use `book` and `event_id` or a `query`. | Needed |
| `find_arbitrage` | Looks for arbitrage in one `sport` across the bookmakers in your key, with profit %, odds per leg and indicative stakes. | Needed |
| `get_pinnacle_fair_odds` | Fair (no-vig) odds and probabilities from Pinnacle prices for one event, plus the edge of another bookmaker with `compare_book`. | Needed, with the Pinnacle add-on |

The Free plan key works for every tool except `get_pinnacle_fair_odds`. Full parameters: <https://oddssocket.com/docs/mcp/>.

## Connect

In a client with a config file, add the entry in [`config.json`](config.json) and put your key in place of `YOUR_KEY`:

```json
{
  "mcpServers": {
    "oddssocket": {
      "url": "https://api.oddssocket.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

In a client that adds remote servers from a form, paste the address above and add the header `Authorization: Bearer YOUR_KEY`. Setup for Cursor, VS Code, Claude Desktop and Codex: <https://oddssocket.com/mcp/>.

Without a key the assistant can still list bookmakers and sports. For the other tools it needs a key, and it sees the bookmakers that key includes. Get one at <https://oddssocket.com/get-key/>.

## Things to ask

- "Which bookmakers does OddsSocket have for Spain?"
- "Find tonight's Real Madrid match and compare the match winner odds."
- "Is there any arbitrage in tennis right now?"

More: <https://oddssocket.com/docs/mcp/> and the guide [How to give Claude, ChatGPT or Cursor live sports odds](https://oddssocket.com/guides/odds-api-mcp-claude/).
