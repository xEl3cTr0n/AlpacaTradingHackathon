// Compile frontend/lib/chart-context.ts to CHART_TEST_BUILD_DIR before running.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import test from "node:test";
const require = createRequire(import.meta.url);
const { matchingChartContext, chartContextLevels, nearbyGexRows, formatSessionDate, strikeHeatmapRows, heatmapSummary, targetCorridorSummary } = require(`${process.env.CHART_TEST_BUILD_DIR}/chart-context.js`);
const fixture = () => ({ symbol: "AAPL", read_only: true, underlying_price: 100,
  swing: { swing_low: 90, swing_high: 110 },
  options_microstructure: { underlying_symbol: "AAPL", put_wall: 95, call_wall: 105, key_gamma_strike: 102, hedge_wall: 99,
    gex_by_strike: [80, 95, 100, 105, 130].map(strike => ({ strike, call_gex: 100, put_gex: -70, net_gex: 30 })) },
});
test("ticker switch removes prior overlays until matching context arrives", () => {
  const old = fixture();
  assert.equal(matchingChartContext("MSFT", old), null);
  assert.deepEqual(chartContextLevels(matchingChartContext("MSFT", old)), []);
  assert.equal(chartContextLevels(matchingChartContext("AAPL", old)).length, 6);
});
test("errors, mixed-symbol payloads, and missing inputs never become levels", () => {
  assert.equal(matchingChartContext("AAPL", fixture(), true), null);
  const mixed = fixture(); mixed.options_microstructure.underlying_symbol = "MSFT";
  assert.equal(matchingChartContext("AAPL", mixed), null);
  assert.deepEqual(chartContextLevels(null), []);
  const partial = fixture(); partial.options_microstructure = null;
  assert.equal(chartContextLevels(partial).length, 2);
  partial.swing.swing_high = NaN;
  assert.equal(chartContextLevels(partial).length, 1);
});
test("GEX profile shows nearby actual strikes without mutating the response", () => {
  const context = fixture(), before = JSON.stringify(context);
  assert.deepEqual(nearbyGexRows(context, 3).map(row => row.strike), [95, 100, 105]);
  assert.equal(JSON.stringify(context), before);
  assert.deepEqual(nearbyGexRows(null), []);
});
test("formatSessionDate standardizes exchange date to America/New_York regardless of local timezone", () => {
  assert.equal(formatSessionDate(null), "unavailable");
  assert.equal(formatSessionDate(""), "unavailable");
  assert.equal(formatSessionDate("invalid-date"), "unavailable");
  assert.equal(formatSessionDate("2026-09-14T04:00:00Z"), "9/14/2026");
});
test("chartContextLevels includes IV walls, POC, VAH, VAL, and Ichimoku Kijun when present", () => {
  const full = {
    ...fixture(),
    iv_levels: { upper_1s: 115, lower_1s: 85, session_upper: 103, session_lower: 97, prior_day_high: 108, prior_day_low: 94 },
    volume_profile: { poc: 101, vah: 108, val: 92 },
    structural_levels: { kijun_sen: 100, session_vwap: 99.5 },
  };
  const levels = chartContextLevels(full);
  // 6 original + 6 IV + 3 volume profile + 2 structural = 17 levels
  assert.equal(levels.length, 17);
  assert(levels.some((l) => l.title === "Weekly +1σ"));
  assert(levels.some((l) => l.title === "Session +1σ"));
  assert(levels.some((l) => l.title === "Prior Day High"));
  assert(levels.some((l) => l.title === "Volume POC"));
  assert(levels.some((l) => l.title === "Ichimoku Kijun"));
  assert(levels.some((l) => l.title === "Session VWAP"));

  const targets = targetCorridorSummary(full);
  assert.equal(targets.spot, 100);
  assert.equal(targets.weeklyUpper, 115);
  assert.equal(targets.dailyUpper, 103);
  assert.equal(targets.priorDayHigh, 108);
});
test("strikeHeatmapRows identifies ATM strike and normalizes intensities", () => {
  const context = {
    symbol: "SPY",
    read_only: true,
    underlying_price: 500,
    options_microstructure: {
      underlying_symbol: "SPY",
      gex_by_strike: [
        { strike: 490, call_gex: 50, put_gex: -100, net_gex: -50, call_oi: 500, put_oi: 2000, call_volume: 100, put_volume: 400, average_iv: 0.22 },
        { strike: 500, call_gex: 300, put_gex: -50, net_gex: 250, call_oi: 4000, put_oi: 1500, call_volume: 1200, put_volume: 300, average_iv: 0.18 },
        { strike: 510, call_gex: 150, put_gex: -20, net_gex: 130, call_oi: 2000, put_oi: 400, call_volume: 600, put_volume: 100, average_iv: 0.19 },
      ],
    },
  };
  const rows = strikeHeatmapRows(context, 10, "strike", "asc");
  assert.equal(rows.length, 3);
  assert.equal(rows[1].strike, 500);
  assert.equal(rows[1].isAtm, true);
  assert.equal(rows[0].isAtm, false);
  assert.equal(rows[1].callOiIntensity, 1.0); // max call oi is 4000 at 500
  assert.equal(rows[0].putOiIntensity, 1.0); // max put oi is 2000 at 490
  assert.equal(rows[1].gexIntensity, 1.0); // max abs net gex is 250 at 500

  const summary = heatmapSummary(context);
  assert.equal(summary.totalCallOi, 6500);
  assert.equal(summary.totalPutOi, 3900);
  assert.equal(summary.totalOi, 10400);
  assert.equal(summary.pcOiRatio, 0.6);
  assert.equal(summary.atmStrike, 500);
  assert.equal(summary.atmIv, 0.18);
});


test("unknown volume remains distinct from observed zero", () => {
  const context = { options_microstructure: { gex_by_strike: [
    { strike: 100, call_volume: 0, put_volume: null },
    { strike: 105, call_volume: 0, put_volume: 11 },
  ] } };
  const rows = strikeHeatmapRows(context);
  assert.equal(rows[0].total_volume, null);
  assert.equal(rows[1].total_volume, 11);
  assert.equal(heatmapSummary(context).totalVolume, null);
  assert.equal(heatmapSummary(context).totalCallVol, 0);
  assert.equal(heatmapSummary(context).totalPutVol, null);
});

test("on-chart level groups preserve coincident references without inventing bands", () => {
  const { groupContextLevels } = require(`${process.env.CHART_TEST_BUILD_DIR}/context-levels-plugin.js`);
  const levels = [
    { title: "Call wall", price: 160, color: "#fbbf24", dashed: false },
    { title: "Hedge wall", price: 160, color: "#a78bfa", dashed: true },
    { title: "Swing high", price: 160.1, color: "#35dc7b", dashed: true },
    { title: "Invalid", price: NaN, color: "#000000", dashed: true },
  ];
  const groups = groupContextLevels(levels);
  assert.equal(groups.length, 2);
  assert.deepEqual(groups[0].titles, ["Call wall", "Hedge wall"]);
  assert.equal(groups[0].price, 160);
  assert.equal(groups[0].gex, true);
  assert.equal(groups[1].gex, false);
  assert.equal(Object.hasOwn(groups[0], "upper"), false);
  assert.equal(levels.length, 4);
});

test("index aliases normalize to SPX without substituting a stock or ETF", () => {
  const { normalizeChartSymbol, cashIndexSymbol } = require(`${process.env.CHART_TEST_BUILD_DIR}/chart-context.js`);
  for (const value of ["SPX", "$spx", "^SPX", "SP:SPX", "SPXW"]) assert.equal(normalizeChartSymbol(value), "SPX");
  assert.equal(normalizeChartSymbol("SPCX"), "SPCX");
  assert.equal(normalizeChartSymbol("SPY"), "SPY");
  assert.equal(cashIndexSymbol("SPX"), true);
  assert.equal(cashIndexSymbol("SPCX"), false);
});

test("workbook zones retain actual price bounds, provenance and availability", () => {
  const data = {symbol:"SPX",read_only:true,generated_at:"2026-10-09T14:00:00Z",
    workbook_gex:{symbol:"SPX",available_from:"2026-10-09T13:00:00Z",zones:[
      {title:"Key gamma",price:100,lower:95,upper:105,construction:"10-point bucket"},
      {title:"Bad bounds",price:100,lower:105,upper:95,construction:"invalid"}
    ]}};
  const levels = chartContextLevels(matchingChartContext("SPX",data));
  assert.equal(levels.length,1);
  assert.equal(levels[0].lower,95);
  assert.equal(levels[0].upper,105);
  assert.equal(levels[0].availableFrom,data.workbook_gex.available_from);
  assert.equal(matchingChartContext("SPY",data),null);
  assert.equal(matchingChartContext("SPX",{...data,workbook_gex:{...data.workbook_gex,symbol:"SPY"}}),null);
});

test("price-zone rendering uses price coordinates and never backpaints before availability", () => {
  const { ContextLevelsPrimitive, validPriceZone, contextStartIndex } = require(`${process.env.CHART_TEST_BUILD_DIR}/context-levels-plugin.js`);
  const level={title:"Key gamma",price:100,lower:90,upper:110,construction:"bucket",color:"#d946ef",dashed:false,availableFrom:"1970-01-01T00:01:00Z"};
  assert.equal(validPriceZone(level),true);
  assert.equal(validPriceZone({...level,lower:120}),false);
  assert.equal(validPriceZone({...level,construction:undefined}),false);
  assert.equal(contextStartIndex("1970-01-01T00:01:01Z",[0,60,120]),2);
  assert.equal(contextStartIndex("1970-01-01T00:10:00Z",[0,60,120]),3);
  assert.equal(contextStartIndex(undefined,[0,60,120]),3);
  const rects=[];
  let scale=2;
  const primitive=new ContextLevelsPrimitive();
  primitive.attached({requestUpdate(){},chart:{timeScale:()=>({logicalToCoordinate:i=>i*10+5})},series:{priceToCoordinate:p=>300-p*scale}});
  const target={useMediaCoordinateSpace:fn=>fn({mediaSize:{width:200,height:300},context:{save(){},restore(){},fillRect(...r){rects.push(r)},strokeRect(){}}})};
  primitive.setData([level],true,[0,60,120]);
  assert.equal(primitive.paneViews()[0].zOrder(),"bottom");
  primitive.paneViews()[0].renderer().draw(target);
  assert.deepEqual(rects.pop(),[15,80,185,40]);
  scale=1;
  primitive.paneViews()[0].renderer().draw(target);
  assert.deepEqual(rects.pop(),[15,190,185,20]);
  primitive.setData([{...level,availableUntil:"1970-01-01T00:02:00Z"}],true,[0,60,120]);
  primitive.paneViews()[0].renderer().draw(target);
  assert.deepEqual(rects.pop(),[15,190,10,20]);
  primitive.setData([{...level,upper:undefined}],true,[0,60,120]);
  primitive.paneViews()[0].renderer().draw(target);
  assert.equal(rects.length,0);
  primitive.setData([],true,[0,60,120]);
  primitive.paneViews()[0].renderer().draw(target);
  assert.equal(rects.length,0);
});

test("overnight levels require observed partial data and remain distinct from GEX", () => {
  const data={symbol:"SPY",read_only:true,generated_at:"2026-10-09T15:00:00Z",overnight:{status:"partial",high:110,low:90,observed_at:"2026-10-09T13:29:00Z"}};
  const levels=chartContextLevels(data);
  assert.equal(levels.length,2);
  assert(levels.every(l=>l.title.startsWith("Observed overnight") && l.lower===undefined));
  assert.deepEqual(chartContextLevels({...data,overnight:{...data.overnight,status:"unavailable"}}),[]);
});

test("cash-index chart accepts only matching informational index candles and values", () => {
  const { matchingChartBars, matchingChartTick, cashIndexSymbol, normalizeChartSymbol } = require(`${process.env.CHART_TEST_BUILD_DIR}/chart-context.js`);
  for (const symbol of ["SPX", "NDX", "DJI", "RUT", "VIX"]) {
    assert.equal(cashIndexSymbol(symbol), true);
    assert.equal(normalizeChartSymbol(`^${symbol}`), symbol);
    const stock = { symbol, bars: [{ close: 100 }] };
    assert.equal(matchingChartBars(symbol, stock), null);
    const index = { ...stock, asset_class: "index", informational_only: true, volume_available: false };
    assert.equal(matchingChartBars(symbol, index), index.bars);
    assert.equal(matchingChartBars(symbol, { ...index, informational_only: false }), null);
    assert.equal(matchingChartBars(symbol, { ...index, symbol: "SPY" }), null);
    assert.equal(matchingChartTick(symbol, { symbol, price: 100 }), undefined);
    const value = { symbol, price: 100, kind: "index_level", informational_only: true };
    assert.equal(matchingChartTick(symbol, value), value);
    assert.equal(matchingChartTick(symbol, { ...value, symbol: "SPCX" }), undefined);
  }
  assert.equal(normalizeChartSymbol("^GSPC"), "SPX");
  assert.equal(cashIndexSymbol("SPY"), false);
  assert.equal(matchingChartBars("AAPL", { symbol: "AAPL", bars: [] }).length, 0);
});

test("hiding level labels keeps source anchors and zone geometry visible", () => {
  const { ContextLevelsPrimitive }=require(`${process.env.CHART_TEST_BUILD_DIR}/context-levels-plugin.js`);
  const primitive=new ContextLevelsPrimitive();
  const lines=[],labels=[],rects=[];
  const ctx={save(){},restore(){},setLineDash(){},beginPath(){},moveTo(...p){lines.push(p)},lineTo(...p){lines.push(p)},stroke(){},fillRect(...p){rects.push(p)},strokeRect(){},fillText(...p){labels.push(p)}};
  primitive.attached({requestUpdate(){},chart:{timeScale:()=>({logicalToCoordinate:i=>i*10})},series:{priceToCoordinate:p=>300-p*2}});
  primitive.setData([{title:"Call wall",price:100,lower:95,upper:105,construction:"observed bucket",color:"#123456",dashed:false,availableFrom:"1970-01-01T00:01:00Z"}],true,[0,60,120],"hidden");
  const target={useMediaCoordinateSpace:fn=>fn({context:ctx,mediaSize:{width:200,height:300}})};
  primitive.paneViews()[0].renderer().draw(target);
  primitive.paneViews()[1].renderer().draw(target);
  assert.deepEqual(rects,[[10,90,190,20]]);
  assert.deepEqual(lines,[[10,100],[200,100]]);
  assert.deepEqual(labels,[]);
});

test("colliding level labels combine in the right margin without moving price anchors", () => {
  const { ContextLevelsPrimitive } = require(`${process.env.CHART_TEST_BUILD_DIR}/context-levels-plugin.js`);
  const labels=[],lines=[];
  const ctx={save(){},restore(){},setLineDash(){},beginPath(){},moveTo(x,y){lines.push([x,y])},lineTo(){},stroke(){},fillRect(){},measureText:t=>({width:t.length*5}),fillText:(text,x,y)=>labels.push({text,x,y})};
  const primitive=new ContextLevelsPrimitive();
  primitive.attached({requestUpdate(){},chart:{timeScale:()=>({logicalToCoordinate:i=>i*10})},series:{priceToCoordinate:p=>300-p}});
  primitive.setData([100,101].map((price,i)=>({price,title:`Level ${i}`,color:"#ff0000",dashed:false,availableFrom:"1970-01-01T00:01:00Z"})),false,[0,60,120]);
  primitive.paneViews()[1].renderer().draw({useMediaCoordinateSpace:fn=>fn({context:ctx,mediaSize:{width:500,height:400}})});
  assert.equal(labels.length,1);
  assert.equal(labels[0].text,"2 levels · 100.00–101.00");
  assert(labels[0].x>300);
  assert(lines.some(([x,y])=>x===10 && y===200));
  assert(lines.some(([x,y])=>x===10 && y===199));
});

test("Structure waits for a close, groups nearby supports and retires breaks", () => {
  const { structureLevels } = require(`${process.env.CHART_TEST_BUILD_DIR}/chart-context.js`);
  const bars = Array.from({length: 26}, (_, i) => ({
    timestamp: new Date(100000 * i).toISOString(), close: 100,
    high: i === 12 ? 104 : 101, low: i === 6 ? 97 : i === 20 ? 97.1 : 99,
  }));
  assert.deepEqual(structureLevels(bars, 25).map(l => l.title), ["Support", "Resistance"]);
  const levels = structureLevels(bars, null);
  assert.equal(levels[0].title, "Support ×2");
  assert.equal(levels[0].price, 97.1);
  assert.equal(levels[1].price, 104);
  bars.push({...bars[25], low: 95, close: 96});
  assert.equal(structureLevels(bars, 26)[0].price, 97.1);
  assert.deepEqual(structureLevels(bars, null).map(l => l.title), ["Resistance"]);
  assert.deepEqual(structureLevels([{close: 100}, ...bars], null), []);
});
