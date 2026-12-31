import test from "node:test";
import assert from "node:assert/strict";
import {duration, comparison, occupancy, historyWindow, amend, platforms,
  futureStops, replayLocations, scenarioTitle, busiestMoment} from "./src/desk/presentation.mjs";

test("peak occupancy groups simultaneous movements",()=>{
  const evt=(time,kind,train_id,resource_id)=>({time,kind,payload:{train_id,resource_id}});
  assert.deepEqual(busiestMoment([], [evt(1,"enter","A","A1"),evt(2,"enter","B","A2"),
    evt(2,"complete","A","A1"),evt(3,"enter","C","A1")],
    [{block:"A1"},{block:"A2"}]),{count:2,step:3});
});

test("scenario titles distinguish replay and configuration",()=>{
  assert.equal(scenarioTitle({rolling:true,family:"normal"}),"Trains already in motion");
  assert.equal(scenarioTitle({family:"opposing"}),"Opposing train movements");
});
test("delay units and baseline denominator",()=>{
  assert.equal(duration(3600,true),"1 priority-hours");
  assert.equal(duration(90),"1.5 min");
  assert.equal(comparison(90,10),10);
  assert.equal(comparison(100,-20),-25);
  assert.equal(comparison(0,0),null);
  assert.equal(duration(null),"Unavailable");
});
test("intersect estimated occupations without double counting",()=>{
  const r=occupancy([{train:"a",start:3,end:15},{train:"b",start:6,estimate:12},{train:"c",start:7,end:9}]);
  assert.deepEqual(r.overlaps,[{start:6,end:12}]);
});
test("open exits and touching endpoints do not create a duration",()=>{
  const r=occupancy([{train:"a",start:3,end:6},{train:"b",start:6,end:9},{train:"c",start:7,end:null}]);
  assert.equal(r.unknown,true);
  assert.deepEqual(r.overlaps,[]);
});
test("newest page and partial oldest page do not duplicate records",()=>{
  assert.deepEqual(historyWindow(13,0),{after:7,limit:6});
  assert.deepEqual(historyWindow(13,1),{after:1,limit:6});
  assert.deepEqual(historyWindow(13,2),{after:0,limit:1});
});
const plan={snapshot_fingerprint:"sample",horizon:500,trains:[{
  train_id:"a",planned_stops:[{platform:"P",arrival:10,departure:30},{platform:"Z",arrival:100,departure:115}],
  occupations:[{resource_id:"P",start:10,end:30},{resource_id:"B",start:30,end:100},{resource_id:"Z",start:100,end:115}],
  holds:[{resource_id:"P",start:26,end:30},{resource_id:"Z",start:112,end:115}]},{train_id:"b"}]};
test("one edit preserves snapshot and other trains, shifts dependent visits and holds in seconds",()=>{
  const old=structuredClone(plan);
  const stop=futureStops(plan.trains[0],0)[0];
  const result=amend(plan,"a",stop,"Q",60);
  assert.deepEqual(plan,old);
  assert.equal(result.snapshot_fingerprint,"sample");
  assert.deepEqual(result.trains[1],plan.trains[1]);
  assert.deepEqual(result.trains[0].occupations[1],{resource_id:"B",start:90,end:160});
  assert.equal(result.trains[0].planned_stops[1].departure,175);
  assert.deepEqual(result.trains[0].holds,[{resource_id:"Q",start:26,end:90},{resource_id:"Z",start:172,end:175}]);
  assert.throws(()=>amend(plan,"a",stop,"P",-1));
});
test("current and past stops are protected",()=>{
  assert.equal(futureStops(plan.trains[0],10).length,1);
  assert.equal(futureStops(plan.trains[0],120).length,0);
});
test("platform candidates match train and station metadata",()=>{
  const r={station:"X",kind:"platform",directions:["UP"],compatible:["Express"],length_m:400};
  const s={trains:[{id:"a",train_class:"Express",direction:"UP",length_m:100,compatible_platforms:["P","Q"]}],
    resources:[{...r,id:"P"},{...r,id:"Q",length_m:75},{...r,id:"Z"}]};
  assert.deepEqual(platforms(s,"a",{station:"X"}).map(x=>x.id),["P"]);
});
test("replay uses recorded events and clears completed occupancy",()=>{
  const events=[{kind:"enter",payload:{train_id:"a",resource_id:"B"}}];
  assert.deepEqual(replayLocations([],events),[["a","B"]]);
  events.push({kind:"complete",payload:{train_id:"a"}});
  assert.deepEqual(replayLocations([],events),[]);
});
