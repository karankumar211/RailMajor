import test from "node:test";
import assert from "node:assert/strict";
import { scenarioNames } from "./src/desk/names.mjs";

const scenario = {
  stations: [
    {id:"NDLS", name:"New Delhi"}, {id:"GZB", name:"Ghaziabad Jn"},
    {id:"CNB", name:"Kanpur Central"}, {id:"PHD", name:"Phaphund"},
  ],
  trains: [{id:"TR_12423", number:"12423", name:"Dibrugarh Rajdhani"}],
  arcs: [
    {id:"a1", source:"CNB", target:"PHD", block:"BLK_CNB_PHD_UP", direction:"UP"},
    {id:"a2", source:"NDLS", target:"GZB", block:"BLK_NDLS_GZB_DN", direction:"DOWN"},
    {id:"a3", source:"GZB", target:"PHD", block:"shared.1", direction:"DOWN"},
    {id:"a4", source:"PHD", target:"GZB", block:"shared.1", direction:"UP"},
  ],
  resources: [
    {id:"NDLS_PF_1", kind:"platform", station:"NDLS"},
    {id:"NDLS_PF_3", kind:"loop", station:"NDLS"},
    {id:"JNC_GZB", kind:"junction", station:"GZB"},
  ],
};
const before = JSON.stringify(scenario);
const names = scenarioNames(scenario);
test("direction and full station names", () => {
  assert.equal(names.resource("BLK_CNB_PHD_UP"), "Kanpur Central → Phaphund · Up");
  assert.equal(names.resource("BLK_NDLS_GZB_DN"), "New Delhi → Ghaziabad Junction · Down");
});
test("shared block has one physical selection", () => {
  assert.equal(names.resource("shared.1"), "Ghaziabad Junction ↔ Phaphund · Both directions");
  assert.deepEqual(names.blocks, ["BLK_CNB_PHD_UP","BLK_NDLS_GZB_DN","shared.1"]);
});
test("platform-like IDs respect the actual resource kind", () => {
  assert.equal(names.resource("NDLS_PF_1"),"New Delhi · Platform 1");
  assert.equal(names.resource("NDLS_PF_3"),"New Delhi · Loop 3");
  assert.equal(names.resource("JNC_GZB"),"Ghaziabad Junction · Junction area");
});
test("complete tokens only, including punctuation in identifiers", () => {
  assert.equal(names.text("TR_12423 at shared.1."),"12423 · Dibrugarh Rajdhani at Ghaziabad Junction ↔ Phaphund · Both directions.");
  assert.equal(names.text("TR_124230 sharedX1"),"TR_124230 sharedX1");
});
test("formatting keeps identifiers and data intact", () => {
  assert.equal(names.resource("future-resource"),"future-resource");
  assert.equal(names.resource(null),"—");
  assert.equal(JSON.stringify(scenario),before);
});
