import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { DEFAULT_WORKSPACE, parseWorkspace, mergeWorkspace, normalizeTicker } = require(process.env.WORKSPACE_TEST_BUILD_DIR + "/workspace-preferences.js");

test("corrupt, null and array storage use display defaults", () => {
  for (const raw of [null, "bad", "null", "[]", "3"]) assert.deepEqual(parseWorkspace(raw), DEFAULT_WORKSPACE);
});
test("ticker input normalizes valid symbols and rejects non-tickers", () => {
  assert.equal(normalizeTicker(" brk.b "), "BRK.B");
  for (const value of ["../env", ".", "SPY<script>", 123, "AAPL260918C00100000", "ABCDEFGHIJK"]) assert.equal(normalizeTicker(value), null);
});
test("display preferences survive round trip and symbol switch", () => {
  const first = mergeWorkspace(null, { symbol: "msft", timeframe: "15Min", rsiMode: "off", showGex: false, quoteSeconds: 10, rail: "watchlist", dock: "orders" });
  assert.equal(first.symbol, "MSFT");
  const next = mergeWorkspace(JSON.stringify(first), { symbol: "AAPL" });
  assert.equal(next.symbol, "AAPL");
  assert.equal(next.timeframe, "15Min");
  assert.equal(next.showGex, false);
  assert.equal(next.dock, "orders");
});
test("unknown fields including order state and secrets are never persisted", () => {
  const next = mergeWorkspace(null, { symbol: "NVDA", token: "fake-token", paper_orders_enabled: true, long_symbol: "FAKE", confirmation: "PAPER", quantity: 99 });
  assert.deepEqual(Object.keys(next).sort(), Object.keys(DEFAULT_WORKSPACE).sort());
  assert.equal(JSON.stringify(next).includes("fake-token"), false);
});
test("every research chart interval survives a display-only preference roundtrip", () => {
  for (const timeframe of ["1Min","5Min","15Min","30Min","60Min","120Min","240Min","1Day"]) {
    const result=mergeWorkspace(null,{timeframe});
    assert.equal(parseWorkspace(JSON.stringify(result)).timeframe,timeframe);
    assert.equal(Object.hasOwn(result,"execution_eligible"),false);
  }
});
test("invalid enums and types cannot enable invalid display state", () => {
  const next = parseWorkspace(JSON.stringify({ timeframe: "10s", rsiMode: "sell", lowVolFilter: "false", showLevels: "false", showGex: 0, quoteSeconds: -1, dock: "live", rail: "admin" }));
  assert.deepEqual(next, DEFAULT_WORKSPACE);
});
test("watchlist is deduplicated, bounded and supports intentionally empty lists", () => {
  assert.deepEqual(parseWorkspace('{"watchlist":["aapl","AAPL"," msft ","../bad",null]}').watchlist, ["AAPL", "MSFT"]);
  assert.deepEqual(parseWorkspace('{"watchlist":[]}').watchlist, []);
  const many = Array.from({ length: 60 }, (_, i) => "A" + String.fromCharCode(65 + Math.floor(i / 26)) + String.fromCharCode(65 + i % 26));
  assert.equal(parseWorkspace(JSON.stringify({ watchlist: many })).watchlist.length, 40);
});
test("study settings keep thinkorswim defaults and reject unsafe lengths", () => {
  assert.equal(DEFAULT_WORKSPACE.vwapDeviation, 2);
  assert.deepEqual([DEFAULT_WORKSPACE.smaFast, DEFAULT_WORKSPACE.smaSlow, DEFAULT_WORKSPACE.momentumLength], [15, 30, 12]);
  const next = mergeWorkspace(null, { smaFast: 9, smaSlow: 21, momentumLength: 10, vwapDeviation: 1.5, vwapAnchor: "week", showRsi: true, dock: "account", side: "news", newsScope: "market" });
  assert.deepEqual([next.smaFast, next.smaSlow, next.momentumLength, next.vwapDeviation, next.vwapAnchor, next.showRsi, next.dock, next.side, next.newsScope], [9, 21, 10, 1.5, "week", false, "account", "news", "market"]);
  const bad = parseWorkspace(JSON.stringify({ smaFast: 0, smaSlow: 2.5, momentumLength: 1e9, vwapDeviation: 7, vwapAnchor: "year", showVwap: "no", side: "admin", newsScope: 1 }));
  assert.deepEqual(bad, DEFAULT_WORKSPACE);
});

test("chart placements migrate old preferences and persist independently", () => {
  const old = parseWorkspace('{"showMomentum":false,"showRsi":true}');
  assert.equal(old.levelDisplay, "chart");
  assert.equal(old.momentumPlacement, "pane");
  assert.equal(old.showMomentum, false);
  const next = mergeWorkspace(JSON.stringify(old), { levelDisplay: "axis", gexZones: false, momentumPlacement: "chart", rsiPlacement: "chart" });
  assert.equal(next.rsiPlacement, "chart");
  assert.equal(next.momentumPlacement, "chart");
  assert.equal(next.gexZones, false);
  assert.equal(next.levelDisplay, "axis");
  const invalid = mergeWorkspace(null, { levelDisplay: "bad", momentumPlacement: "bad", rsiPlacement: "bad", gexZones: "yes" });
  assert.deepEqual(invalid, DEFAULT_WORKSPACE);
});

const { DEFAULT_DISPLAY, displayForSymbol, levelsForDensity, chartColors } = require(process.env.WORKSPACE_TEST_BUILD_DIR + "/display-preferences.js");
test("saved display toggles migrate old storage and roundtrip without execution state", () => {
  assert.deepEqual(parseWorkspace('{"symbol":"NVDA"}').display, DEFAULT_DISPLAY);
  const display = { ...DEFAULT_DISPLAY, layout:"chart_focus", showCompanion:true, companionSymbol:"qqq", companionTimeframe:"15Min", showSidePanel:true, scannerWidth:420, levels:"nearest", bubbles:"comfortable", labels:"hidden", indicators:"hidden", palette:"blue_orange", enable_paper_orders:true, token:"not-a-real-token" };
  const saved = mergeWorkspace(null, {display});
  assert.equal(saved.display.companionSymbol,"QQQ");
  assert.equal(saved.display.companionTimeframe,"15Min");
  assert.equal(saved.display.layout,"chart_focus");
  assert.equal(saved.display.palette,"blue_orange");
  assert.equal(saved.display.showCompanion,true);
  assert.equal(Object.hasOwn(saved.display,"enable_paper_orders"),false);
  assert.equal(JSON.stringify(saved).includes("not-a-real-token"),false);
  assert.deepEqual(parseWorkspace(JSON.stringify(saved)),saved);
  const invalid = mergeWorkspace(null,{display:{layout:"live",showCompanion:"true",companionSymbol:"../env",companionTimeframe:"1s",scannerWidth:900,palette:"invisible",levels:"invent",labels:0}});
  assert.deepEqual(invalid.display,DEFAULT_DISPLAY);
});
test("per-symbol display overrides inherit defaults and never cross ticker boundaries", () => {
  const saved = mergeWorkspace(null,{display:{...DEFAULT_DISPLAY,palette:"blue_orange"},displayOverrides:{NVDA:{levels:"nearest",showCompanion:true,token:"never-store"},AAPL:{labels:"hidden"},"../env":{showCompanion:true}}});
  assert.equal(displayForSymbol(saved,"NVDA").levels,"nearest");
  assert.equal(displayForSymbol(saved,"NVDA").showCompanion,true);
  assert.equal(displayForSymbol(saved,"AAPL").showCompanion,false);
  assert.equal(displayForSymbol(saved,"AAPL").palette,"blue_orange");
  assert.deepEqual(displayForSymbol(saved,"SPY"),saved.display);
  assert.equal(Object.hasOwn(saved.displayOverrides.NVDA,"token"),false);
  assert.equal(Object.hasOwn(saved.displayOverrides,"../env"),false);
  const reset=mergeWorkspace(JSON.stringify(saved),{display:{...DEFAULT_DISPLAY}});
  assert.equal(displayForSymbol(reset,"NVDA").palette,"standard");
  assert.equal(displayForSymbol(reset,"NVDA").levels,"nearest");
});
test("level density preserves exact prices, coincident anchors and unavailable spot evidence", () => {
  const levels=[{price:90,id:"far-low"},{price:99,id:"near-low"},{price:101,id:"near-high"},{price:101,id:"coincident"},{price:110,id:"far-high"}];
  const original=JSON.stringify(levels);
  assert.deepEqual(levelsForDensity(levels,"nearest",100).map(l=>l.id),["far-low","near-low","near-high","coincident","far-high"]);
  assert.equal(levelsForDensity(levels,"all",100),levels);
  assert.equal(levelsForDensity(levels,"nearest",null),levels);
  assert.deepEqual(levelsForDensity(levels,"hidden",100),[]);
  assert.deepEqual(levelsForDensity([],"nearest",100),[]);
  assert.equal(JSON.stringify(levels),original);
  assert.notEqual(chartColors("standard").up,chartColors("blue_orange").up);
  assert.notEqual(chartColors("blue_orange").up,chartColors("blue_orange").down);
});

test("nearest context keeps at most two distinct prices on each side", () => {
  const levels=[90,95,99,101,102,110].map(price=>({price}));
  assert.deepEqual(levelsForDensity(levels,"nearest",100).map(l=>l.price),[95,99,101,102]);
  assert.equal(DEFAULT_DISPLAY.levels,"nearest");
});

test("old RSI preferences cannot restore retired chart studies or marks", () => {
  const migrated=parseWorkspace(JSON.stringify({showRsi:true,rsiMode:"reversal"}));
  assert.equal(migrated.showRsi,false);
  assert.equal(migrated.rsiMode,"off");
});

test("swing and intraday intervals survive independent changes", () => {
  const older = parseWorkspace(JSON.stringify({ timeframe: "15Min" }));
  assert.equal(older.swingTimeframe, "1Day");
  const saved = mergeWorkspace(JSON.stringify(older), { horizon: "months", swingTimeframe: "240Min" });
  assert.equal(saved.timeframe, "15Min");
  assert.equal(saved.horizon, "months");
  assert.equal(saved.swingTimeframe, "240Min");
  assert.equal(mergeWorkspace(null, {horizon:"invalid"}).horizon, DEFAULT_WORKSPACE.horizon);
});

test("position research survives a reload", () => {
  assert.equal(parseWorkspace(JSON.stringify({horizon:"position"})).horizon,"position");
});
