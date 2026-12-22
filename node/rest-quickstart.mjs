// OddsSocket REST quickstart for Node.js 18 or later (no packages needed).
//
// 1. Lists the bookmakers (no key needed).
// 2. Shows what your key includes.
// 3. Reads the odds of one bookmaker and prints the match winner prices.
//
// Run:  ODDSSOCKET_KEY=os_live_... node rest-quickstart.mjs pinnacle soccer
// Docs: https://oddssocket.com/docs/rest/

const BASE = "https://api.oddssocket.com";
const KEY = process.env.ODDSSOCKET_KEY ?? "";

async function get(path, params = {}) {
  const url = new URL(path, BASE);
  for (const [k, v] of Object.entries(params)) if (v != null) url.searchParams.set(k, v);
  const headers = KEY ? { "x-api-key": KEY } : {};
  let res = await fetch(url, { headers });
  if (res.status === 429) {
    // Too many requests per second: wait as long as the server says, then try once more.
    await new Promise((r) => setTimeout(r, Number(res.headers.get("retry-after") ?? 1) * 1000));
    res = await fetch(url, { headers });
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    // Every error has the same shape: { error: { code, message } }
    throw new Error(`HTTP ${res.status} ${body.error?.code ?? ""}: ${body.error?.message ?? ""}`);
  }
  return body;
}

const [book = "pinnacle", sport = "soccer"] = process.argv.slice(2);

const books = await get("/v1/books");
const ready = books.books.filter((b) => b.status === "ready");
console.log(`${books.count} bookmakers, ${ready.length} ready now`);

if (!KEY) {
  console.log("Set ODDSSOCKET_KEY to read odds. A free key: https://oddssocket.com/get-key/");
  process.exit(1);
}

const me = await get("/v1/me");
console.log("Your key includes:", me.books, "| requests per second:", me.rps);

let cursor = null;
for (let page = 0; page < 3; page++) { // three pages are enough for a demo
  const data = await get("/v1/odds", { book, sport, limit: 50, cursor });
  for (const event of data.events) {
    // Specials ("Both teams to score?", outrights) carry a `special` field and no teams.
    if (event.special || !event.home || !event.away) continue;
    for (const market of event.markets) {
      const winner = market.type === "moneyline" || market.type === "moneyline_3way";
      if (winner && market.period === "game" && market.active) {
        const prices = market.selections.map((s) => `${s.outcome} ${s.odds}`).join("  ");
        console.log(`${event.home} v ${event.away}: ${prices}`);
      }
    }
  }
  cursor = data.next_cursor;
  if (cursor === null) break;
}
