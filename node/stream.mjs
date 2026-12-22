// OddsSocket WebSocket client for Node.js.
//
// Connects, subscribes, keeps a copy of every event in memory and prints
// each price change. Reconnects with a growing wait.
//
// Run:  npm install && ODDSSOCKET_KEY=os_live_... node stream.mjs pinnacle bet365
// Docs: https://oddssocket.com/docs/websocket/

import WebSocket from "ws";

const URL_WS = "wss://api.oddssocket.com/v1/stream";
const KEY = process.env.ODDSSOCKET_KEY ?? "";
const books = process.argv.slice(2).length ? process.argv.slice(2) : ["pinnacle"];

if (!KEY) {
  console.log("Set ODDSSOCKET_KEY. WebSocket needs a paid plan or a trial: https://oddssocket.com/pricing/");
  process.exit(1);
}

// state: book -> Map(event id -> event), event.markets: Map(market id -> market),
// market.selections: Map(selection id -> selection)
const state = new Map();

const indexMarket = (m) => ({ ...m, selections: new Map((m.selections ?? []).map((s) => [s.id, s])) });
const indexEvent = (e) => ({ ...e, markets: new Map((e.markets ?? []).map((m) => [m.id, indexMarket(m)])) });

// Applies one entry of a delta. Operations on unknown events or markets are skipped.
function applyChange(book, c) {
  if (!state.has(book)) state.set(book, new Map());
  const events = state.get(book);
  if (c.op === "event") return void events.set(c.event.id, indexEvent(c.event));
  if (c.op === "event_remove") return void events.delete(c.id);
  if (c.op === "event_update") {
    const { op, id, ...fields } = c;
    if (events.has(id)) Object.assign(events.get(id), fields);
    return;
  }
  const event = events.get(c.event_id);
  if (!event) return;
  if (c.op === "market") return void event.markets.set(c.market.id, indexMarket(c.market));
  if (c.op === "market_remove") return void event.markets.delete(c.id);
  if (c.op === "market_update") {
    const { op, event_id, id, ...fields } = c;
    if (event.markets.has(id)) Object.assign(event.markets.get(id), fields);
    return;
  }
  const market = event.markets.get(c.market_id);
  if (!market) return;
  if (c.op === "selection_remove") return void market.selections.delete(c.id);
  if (c.op === "odds") {
    const { op, event_id, market_id, ...fields } = c;
    const old = market.selections.get(c.id)?.odds;
    market.selections.set(c.id, { ...market.selections.get(c.id), ...fields });
    console.log(`${book} | ${event.home} v ${event.away} | ${market.type} ${c.outcome}: ${old} -> ${c.odds}`);
  }
}

let wait = 1;

function connect() {
  // From a server the key goes in the x-api-key header when connecting.
  const ws = new WebSocket(URL_WS, { headers: { "x-api-key": KEY } });
  const fresh = new Set(); // books whose new snapshot has started on this connection

  ws.on("open", () => ws.send(JSON.stringify({ type: "subscribe", books })));

  ws.on("message", (raw) => {
    const msg = JSON.parse(raw);
    switch (msg.type) {
      case "welcome":
        wait = 1;
        break;
      case "subscribed":
        console.log("subscribed:", msg.books, "| denied:", msg.denied, "| unknown:", msg.unknown);
        break;
      case "snapshot":
        // A new snapshot replaces everything held for that bookmaker.
        if (!fresh.has(msg.book)) {
          state.set(msg.book, new Map());
          fresh.add(msg.book);
        }
        for (const e of msg.events) state.get(msg.book).set(e.id, indexEvent(e));
        break;
      case "snapshot_end":
        console.log(`${msg.book} is complete: ${state.get(msg.book)?.size ?? 0} events`);
        break;
      case "delta":
        for (const c of msg.changes) applyChange(msg.book, c);
        break;
      case "status":
        console.log(`${msg.book} is ${msg.state}`);
        if (msg.state === "syncing") fresh.delete(msg.book); // a new snapshot follows
        break;
      case "error":
        console.log("error:", msg.code, msg.message);
        break;
    }
  });

  ws.on("unexpected-response", (req, res) => {
    // A wrong key on connect is answered with HTTP 401 and the WebSocket does not open.
    console.log(`connection refused: HTTP ${res.statusCode}, check your key`);
    process.exit(1);
  });

  ws.on("error", (e) => console.log("connection error:", e.message));

  ws.on("close", (code) => {
    if (code === 4001 || code === 4003) {
      // Wrong, switched off or expired key: retrying will not help.
      console.log(`closed (${code}), check your key`);
      process.exit(1);
    }
    // No resume: after reconnecting you get a full snapshot again.
    console.log(`closed (${code}), reconnecting in ${wait} s`);
    setTimeout(connect, wait * 1000);
    wait = Math.min(wait * 2, 30);
  });
}

connect();
