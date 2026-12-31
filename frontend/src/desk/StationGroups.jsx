import { useNames } from "./shared";

export default function StationGroups({data, inspect, selected, hot}) {
  const names = useNames(data.scenario);
  const groups = new Map();
  for (const pos of data.state.positions) {
    const id = pos.train_id;
    const t = data.scenario.trains.find(x => x.id === id);
    const place = data.scenario.resources.find(r => r.id === pos.resource_id)?.station;
    const [status,station] = pos.lifecycle === "NOT_RELEASED" ? ["○ Origin · not released",t.origin] :
      pos.lifecycle === "COMPLETED" ? ["✓ Completed",t.destination] : ["■ At station",place];
    if (!station) continue;
    const key = status + " / " + names.station(station);
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(id);
  }
  return <div className="stationGroups">
    {[...groups].map(([key,ids]) => <div key={key}>
      <strong>{key} ({ids.length})</strong>
      <div>{ids.map(id => <button key={id} type="button" title={names.train(id)+" · "+id}
        aria-label={"Inspect "+names.train(id)} aria-pressed={selected===id}
        className={hot.has(id) ? "inConflict" : ""} onClick={()=>inspect(id)}>{names.number(id)}</button>)}</div>
    </div>)}
  </div>;
}
