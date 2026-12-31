// Display-only indexes. Never derive request values from these strings.
const methods = new Map(Object.entries({
  FCFS: "First come, first served",
  EDD: "Earliest due date",
  DELAY: "Most delayed first",
  STATIC: "Static priority",
  AGING: "Priority with waiting time",
  CP: "Constraint solver",
  "CP-SAT": "Constraint solver",
  "GNN-CP": "Graph-assisted solver",
  "PPO-CP": "Policy-assisted solver",
  GNN: "Graph neural network",
  PPO: "Learned dispatch policy",
  MultiHint: "Multiple conventional hints",
  Portfolio: "Best of five rules",
}));
export const method = code => methods.get(code) ?? code;
export const direction = code => ({ UP: "Up", DOWN: "Down", DN: "Down" })[code] ?? code;
export const scenarioName = id => id?.replace(/^graph-(\d+)$/, "Scenario $1");
const missing = "—";

export function scenarioNames(s = {}) {
  const stations = new Map((s.stations ?? []).map(t =>
    [t.id, t.name.replace(/\bJn\.?(?=\s|$)/gi, "Junction")]));
  const station = id => stations.get(id) ?? id ?? missing;
  const trains = new Map((s.trains ?? []).map(t => [t.id,t]));
  const number = id => trains.get(id)?.number || id || missing;
  const train = id => {
    const t = trains.get(id);
    return t ? [t.number,t.name].filter(Boolean).join(" · ") || id : id || missing;
  };
  const labels = new Map(stations);
  const blocks = new Map();
  const bidirectional = new Set();
  const resources = new Map((s.resources ?? []).map(r => [r.id,r]));
  for (const a of s.arcs ?? []) {
    if (!blocks.has(a.block)) blocks.set(a.block, []);
    blocks.get(a.block).push(a);
    labels.set(a.id, station(a.source)+" → "+station(a.target)+" · "+direction(a.direction));
  }
  for (const [id, arcs] of blocks) {
    const a = arcs[0];
    const both = resources.get(id)?.directions?.length === 2 ||
      arcs.some(b => b.source === a.target && b.target === a.source);
    if (both) bidirectional.add(id);
    labels.set(id, station(a.source)+(both ? " ↔ " : " → ")+station(a.target)+
      " · "+(both ? "Both directions" : direction(a.direction)));
  }
  for (const r of resources.values()) {
    if (blocks.has(r.id)) continue;
    const kind = {platform:"Platform",loop:"Loop",junction:"Junction",block:"Block"}[r.kind];
    const suffix = r.id.match(/(?:_|-)(\d+)$/)?.[1];
    const place = station(r.station);
    if (kind && r.station) {
      const type = r.kind === "junction" && place.endsWith(" Junction") ? "Junction area" : kind;
      labels.set(r.id, place+" · "+type+(suffix ? " "+suffix : ""));
    }
  }
  for (const t of trains.values()) labels.set(t.id,train(t.id));
  for (const d of s.disruptions ?? []) labels.set(d.id,d.kind.replaceAll("_"," ")+" · "+(labels.get(d.target) ?? d.target));
  const resource = id => labels.get(id) ?? id ?? missing;
  const tokens = [...labels.keys(), ...methods.keys()].filter(Boolean)
    .sort((a,b) => b.length-a.length).map(id => id.replace(/[.*+?^$(){}|[\]\\]/g, "\\$&"));
  const pattern = new RegExp("(?<![A-Za-z0-9_])(?:"+tokens.join("|")+")(?![A-Za-z0-9_])","g");
  const text = value => String(value ?? missing)
    .replace(pattern, id => labels.get(id) ?? method(id))
    .replace(/\(([A-Z]+(?:_[A-Z]+)+)\)/g, (_, reason) => "(" + reason.toLowerCase().replaceAll("_", " ") + ")");
  return { station, number, train, resource, text, bidirectional, blocks: [...blocks.keys()] };
}
