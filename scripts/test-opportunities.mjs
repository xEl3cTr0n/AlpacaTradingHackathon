import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { FRAMES, quoteFreshness, currentEvent, newAlerts, coalesceAlerts, liveNotifications, chartBubbles } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/opportunities.js");
const { ResearchBubblesPrimitive } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/research-bubbles-plugin.js");
const now = Date.parse("2026-10-02T15:00:00Z");
const iso = offset => new Date(now+offset).toISOString();
const event = patch => ({id:"SPY:5m:call:breakout",symbol:"SPY",timeframe:"5m",side:"call",confirmed_at:iso(0),expires_at:iso(900_000),validity:"active",alert_ready_at:iso(0),alert_eligible:true,alignment:"aligned",trade_map:{popup_qualified:true},...patch});
const board = events => ({session_open:true,status:"ready",evaluated_at:iso(0),opportunities:[{symbol:"SPY",frames:FRAMES.map(timeframe => ({timeframe,health:"ready"})),events}]});

test("cached quote timestamps age; response retrieval does not reset freshness", () => {
  const leg={bid:1,ask:1.1,freshness:"fresh",quote_at:iso(-29_000)};
  assert.equal(quoteFreshness(leg,now),"fresh");
  assert.equal(quoteFreshness(leg,now+2_000),"stale");
  assert.equal(quoteFreshness({bid:1,ask:1.1,freshness:"unknown",quote_at:null},now),"unknown");
  assert.equal(quoteFreshness({bid:1,ask:1.1,freshness:"fresh",quote_at:iso(10_000)},now),"invalid");
  assert.equal(quoteFreshness({bid:1,ask:1.1,freshness:"invalid",quote_at:iso(0)},now),"invalid");
  assert.equal(quoteFreshness({bid:null,ask:1.1,freshness:"unknown",quote_at:iso(0)},now),"unknown");
});
test("baseline and refresh cannot replay notifications; delayed alignment can notify once", () => {
  const seen=new Set();
  assert.deepEqual(newAlerts(board([event()]),seen,true,now),[]);
  assert.deepEqual(newAlerts(board([event()]),seen,false,now+10_000),[]);
  const second=event({id:"new-setup",alert_ready_at:null});
  assert.deepEqual(newAlerts(board([second]),seen,false,now),[]);
  second.alert_ready_at=iso(0);
  assert.equal(newAlerts(board([second]),seen,false,now).length,1);
  assert.deepEqual(newAlerts(board([second]),seen,false,now),[]);
});
test("stale, closed, invalidated, unknown and conflicting signals cannot pop up", () => {
  for (const patch of [{session_open:false},{status:"unavailable"},{evaluated_at:iso(-46_000)}]) {
    assert.deepEqual(newAlerts({...board([event()]),...patch},new Set(),false,now),[]);
  }
  for (const patch of [{validity:"invalidated"},{expires_at:iso(0)},{alignment:"active_conflict"},{trade_map:{popup_qualified:false}}]) {
    assert.deepEqual(newAlerts(board([event(patch)]),new Set(),false,now),[]);
  }
  const unknown=board([event()]); unknown.opportunities[0].frames.find(f=>f.timeframe==="5m").health="missing";
  assert.deepEqual(newAlerts(unknown,new Set(),false,now),[]);
  assert.equal(currentEvent(event(),now+900_000),false);
});
test("timeframes and duplicate signals group by candle and direction", () => {
  const bars=[{timestamp:iso(-300_000),open:99,high:101,low:98,close:100,volume:1}];
  const events=FRAMES.map((timeframe,i)=>event({id:String(i),timeframe,side:"put"}));
  const points=chartBubbles(events,bars,[iso(0)],now);
  assert.equal(points.length,1);
  assert.deepEqual(points[0].events.map(e=>e.timeframe),FRAMES);
  assert.equal(points[0].stack,0);
  const duplicates=chartBubbles([events[0],events[0],event({id:"another",timeframe:"1m",side:"put"})],bars,[iso(0)],now);
  assert.equal(duplicates.length,1);
  assert.equal(duplicates[0].events.length,2);
  const split=chartBubbles([...events,event({id:"call"})],bars,[iso(0)],now);
  assert.equal(split.find(p=>p.event.id==="call").stack,0);
});
test("no labels on earlier, missing or still-forming display candles", () => {
  const bars=[{timestamp:iso(-300_000),high:101,low:98,close:100,volume:1}];
  assert.deepEqual(chartBubbles([event()],bars,[iso(-1)],now),[]);
  assert.deepEqual(chartBubbles([event()],bars,[iso(1)],now),[]);
  assert.deepEqual(chartBubbles([event()],bars,[],now),[]);
  assert.deepEqual(chartBubbles([event({confirmed_at:iso(1)})],bars,[iso(0)],now),[]);
});
test("historical events retain evidence labels while live eligibility expires", () => {
  const historical=event({validity:"target_reached"});
  const points=chartBubbles([historical],[{timestamp:iso(-300_000),high:101,low:98,close:100,volume:1}],[iso(0)],now);
  assert.equal(points.length,1);
  assert.equal(currentEvent(historical,now),false);
});
test("simultaneous same-stock notifications coalesce without merging chart events", () => {
  const events=[event(),event({id:"SPY:15m",timeframe:"15m"}),event({id:"QQQ:5m",symbol:"QQQ"}),event()];
  const groups=coalesceAlerts(events,now);
  assert.equal(groups.length,2);
  assert.deepEqual(groups[0].map(e=>e.timeframe),["5m","15m"]);
  assert.equal(groups[1][0].symbol,"QQQ");
});

test("attention cues disappear when newer evidence withdraws eligibility", () => {
  const alerts=[event()];
  assert.equal(liveNotifications(board(alerts),alerts,now).length,1);
  assert.deepEqual(liveNotifications(board([event({alert_eligible:false,alignment:"active_conflict"})]),alerts,now),[]);
  assert.deepEqual(liveNotifications(board([event({timeframe:"1m",confirmed_at:iso(-61_000)})]),alerts,now),[]);
});

test("dense canvas signals cluster with a representative hit target without changing the scale", () => {
  const primitive=new ResearchBubblesPrimitive();
  const drawn=[];
  const ctx={font:"",globalAlpha:1,strokeStyle:"",fillStyle:"",textAlign:"",textBaseline:"",measureText:()=>({width:14}),beginPath(){},moveTo(){},lineTo(){},stroke(){},fill(){},roundRect(){},fillText(text,x,y){drawn.push({text,x,y});}};
  primitive.attached({requestUpdate(){},chart:{timeScale:()=>({timeToCoordinate:()=>199,timeToIndex:()=>1})},series:{priceToCoordinate:()=>220}});
  primitive.setData(FRAMES.map((timeframe,stack)=>({event:event({id:String(stack),timeframe,side:"put"}),time:1,high:101,low:98,stack})));
  primitive.paneViews()[0].renderer().draw({useMediaCoordinateSpace:fn=>fn({context:ctx,mediaSize:{width:200,height:600}})});
  assert.deepEqual(drawn.map(p=>p.text),["PUT 8 TF ×8"]);
  assert.equal(primitive.hitTest(drawn[0].x,drawn[0].y)?.externalId,"7");
  assert.equal(primitive.autoscaleInfo(5,10),null,"off-screen events do not distort autoscale");
  assert.equal(primitive.autoscaleInfo(0,2),null);
  primitive.detached();
  assert.equal(primitive.hitTest(drawn[0].x,drawn[0].y),null);
});

test("bubble density is presentation only and hidden bubbles lose hit targets and autoscale margins", () => {
  const primitive=new ResearchBubblesPrimitive(),drawn=[];
  const ctx={font:"",globalAlpha:1,measureText:()=>({width:14}),beginPath(){},moveTo(){},lineTo(){},stroke(){},fill(){},roundRect(){},fillText(text,x,y){drawn.push({text,x,y,color:this.strokeStyle})}};
  primitive.attached({requestUpdate(){},chart:{timeScale:()=>({timeToCoordinate:()=>100,timeToIndex:()=>1})},series:{priceToCoordinate:()=>220}});
  const original=event();
  primitive.setData([{event:original,time:1,high:101,low:98,stack:0}]);
  const target={useMediaCoordinateSpace:fn=>fn({context:ctx,mediaSize:{width:200,height:600}})};
  primitive.setPresentation("comfortable","blue_orange");
  primitive.paneViews()[0].renderer().draw(target);
  assert.equal(ctx.font,"600 13px system-ui");
  assert.equal(drawn[0].color,"#56b4e9");
  assert.equal(primitive.autoscaleInfo(0,2),null);
  assert.equal(primitive.hitTest(drawn[0].x,drawn[0].y)?.externalId,original.id);
  primitive.setPresentation("hidden","standard");
  assert.equal(primitive.hitTest(drawn[0].x,drawn[0].y),null);
  assert.equal(primitive.autoscaleInfo(0,2),null);
  primitive.paneViews()[0].renderer().draw(target);
  assert.equal(drawn.length,1);
  assert.equal(original.alert_eligible,true);
});

test("Pair costs include both legs and disappear on stale quotes", () => {
  const { pairSummary } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/opportunities.js");
  const leg = {bid:1,ask:1.25,midpoint:1.125,quote_at:iso(0),freshness:"fresh",strike:100,expiration:"2026-10-09",gamma:.1,theta:-.2,vega:null};
  const pair = {status:"available",call:leg,put:leg};
  assert.deepEqual(pairSummary(pair, now), {mid:2.25,crossing:.5,gamma:.2,theta:-.4,vega:null});
  assert.equal(pairSummary(pair, now + 31000), null);
  assert.equal(pairSummary({...pair,put:{...leg,strike:105}},now),null);
});

test("swing rows prioritize the requested horizon and leave stale or absent symbols last", () => {
  const { swingRows } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/opportunities.js");
  const sample = (symbol, state, health = "ready") => ({
    symbol, average_dollar_volume: 1, swings: [
      {horizon: "days", health:"ready", state:"wait"},
      {horizon: "months", state, health},
    ]
  });
  const items = [sample("A","breakout","stale"),sample("B","watch"),sample("C","breakout"),sample("D","wait")];
  assert.deepEqual(swingRows(items, "months").map(row => row.item.symbol), ["C","B","D","A"]);
  assert.deepEqual(swingRows(items, "days").map(row => row.item.symbol), ["A","B","C","D"]);
});

test("daily model filter requires a matching, ready long breakout", () => {
  const { workbookLong } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/opportunities.js");
  const item = {tactical:{score_5:2.8, condition:"long", as_of:iso(0)}};
  const price = {direction:"bullish",health:"ready",state:"breakout",as_of:iso(0)};
  assert.equal(workbookLong(item,price), true);
  for (const change of [{state:"watch"},{as_of:iso(-60000)},{direction:"bearish"},{health:"stale"}])
    assert.equal(workbookLong(item,{...price,...change}),false);
  for(const condition of ["unavailable","wait","exit"])
    assert.equal(workbookLong({tactical:{...item.tactical,condition}},price),false);
});

test("fast momentum cannot qualify an expired or mismatched intraday setup", () => {
  const { pulseAgrees } = require(process.env.WORKSPACE_TEST_BUILD_DIR+"/opportunities.js");
  const event = {id:"e",timeframe:"5m",side:"put",validity:"active",confirmed_at:iso(-1000),expires_at:iso(6000)};
  const frame = {timeframe:"5m",health:"ready",event_id:"e",pulse:{bias:"bearish"}};
  const item = {headline_event_id:"e",events:[event],frames:[frame]};
  assert.equal(pulseAgrees(item,now),true);
  assert.equal(pulseAgrees(item,now+6000),false);
  for (const change of [{health:"missing"},{event_id:"old"},{pulse:null},{pulse:{bias:"bullish"}}])
    assert.equal(pulseAgrees({...item,frames:[{...frame,...change}]},now),false);
});
