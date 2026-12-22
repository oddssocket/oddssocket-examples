# OddsSocket MCP server

An AI assistant can read odds through the OddsSocket MCP server. It is a remote server, so there is nothing to install.

```
https://api.oddssocket.com/mcp
```

It has three tools and all of them only read. It cannot place bets or change your account.

| Tool | What it does | Key |
| --- | --- | --- |
| `list_books` | Lists bookmakers with their status and event counts. Filters: `search`, `country`, `only_ready`, `mine`, `limit`, `offset`. | Not needed |
| `list_events` | Lists the events one bookmaker offers, without odds. Needs `book`. Filters: `sport`, `live`, `search`, `limit`, `cursor`. | Needed |
| `get_odds` | Reads the current markets and decimal odds of one event at one bookmaker. Needs `book` and `event_id`. Filters: `market_types`, `period`, `max_markets`. | Needed |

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

In a client that adds remote servers from a form, paste the address above and add the header `Authorization: Bearer YOUR_KEY`.

Without a key the assistant can still list bookmakers. To list events and read odds it needs a key, and it sees the bookmakers that key includes. Get one at <https://oddssocket.com/get-key/>.

## Things to ask

- "Which bookmakers does OddsSocket have for Spain?"
- "List tonight's soccer events at Pinnacle."
- "What are the match winner odds for that event?"

The usual order is `list_books` to find the bookmaker id, `list_events` to find the match, and `get_odds` to read its prices.

More: <https://oddssocket.com/docs/mcp/> and the guide [How to give Claude, ChatGPT or Cursor live sports odds](https://oddssocket.com/guides/odds-api-mcp-claude/).
