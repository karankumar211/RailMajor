import { historyWindow, duration } from "./presentation.mjs";
import { scenarioName } from "./names.mjs";
import { useNames } from "./shared";
import { useState, useEffect } from "react";
import { clock, label, tag, details, api } from "./shared";
import { Table, Card } from "./panels";
export default function Archive({ run, target }) {
  const [page, move] = useState(0),
    [list, save] = useState(null),
    [check, set] = useState(null),
    [item, view] = useState(null),
    [err, fail] = useState("");
  const [filter, search] = useState("");
  const names = useNames(item?.event.context?.scenario);
  const options = item?.event.presented?.options ?? [];
  const index = options.findIndex(o => o.id === item?.event.selected);
  const chosen = options[index];
  useEffect(() => {
    let live=true;
    async function load() {
      const v=await api("audit/verify");
      const {after,limit}=historyWindow(v.sequence,page);
      const result=limit ? await api("audit/history?limit="+limit+"&after="+after) : {events:[]};
      if (!live) return;
      set(v);
      save({events:result.events.slice().reverse(),older:after>0});
    }
    load().catch(e=>{if(live) fail(e.message);});
    return ()=>{live=false;};
  }, [page]);
  useEffect(()=>{
    if (!target) return;
    let live=true;
    api("audit/replay/"+target).then(x=>{if(live) view(x);}).catch(e=>{if(live) fail(e.message);});
    return ()=>{live=false;};
  },[target]);
  useEffect(()=>{
    if (item) document.querySelector(".replaySummary")?.scrollIntoView({block:"start"});
  },[item]);
  function download(format) {
    run("Verifying and exporting evidence", async () => {
      const parts = [];
      let n = 0;
      while (n < check.sequence) {
        const res = await api(
          "audit/export/" +
            format +
            "?after=" +
            n +
            "&limit=" +
            Math.min(10, check.sequence - n),
          null,
          null,
          true,
        );
        if (format === "csv") {
          const text = await res.text();
          parts.push(n ? text.slice(text.indexOf("\n") + 1) : text);
        } else parts.push(...(await res.json()));
        n += 10;
      }
      const url = URL.createObjectURL(
        new Blob(format === "csv" ? parts : [JSON.stringify(parts)]),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = "railopt-audit." + format;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    });
  }
  return (
    <>
      {err && <p role="alert">{err}</p>}
      <Card
        title="Append-only decision ledger"
        action={
          check &&
          tag(
            check.valid ? "CHAIN VERIFIED" : "INTEGRITY FAILURE",
            check.valid ? "green" : "amber",
          )
        }
      >
        {check && (
          <>
            <p>
              {check.sequence} events · SHA-256 ·{" "}
              {check.anchored
                ? "External checkpoint"
                : "Internal consistency only • no trusted checkpoint"}{" "}
            </p>
            {!check.valid && details("Chain errors", check.errors)}
          </>
        )}
        <label>
          Newest first · Filter this page
          <input
            type="search"
            value={filter}
            placeholder="Controller, scenario or event"
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <Table
          heads={["#", "UTC", "Controller ID", "Scenario", "Event", "Evidence"]}
          rows={(list?.events || [])
            .filter((e) =>
              [e.controller, e.scenario, scenarioName(e.scenario), label(e.kind)]
                .join(" ")
                .toLowerCase()
                .includes(filter.toLowerCase()),
            )
            .map((e) => [
              e.sequence,
              e.timestamp.slice(0, 19).replace("T", " "),
              e.controller,
              <span key={e.sequence} title={e.scenario}>{scenarioName(e.scenario)}</span>,
              tag(label(e.kind)),
              <button
                key={e.sequence}
                className="outline"
                onClick={() =>
                  run("Reconstructing snapshot", async () =>
                    view(await api("audit/replay/" + e.sequence)),
                  )
                }
              >
                Replay
              </button>,
            ])}
        />
        <div className="tools">
          <button
            className="outline"
            disabled={!page}
            onClick={() => move(page-1)}
          >
            Newer records
          </button>
          <button
            className="outline"
            disabled={!list?.older}
            onClick={() => move(page+1)}
          >
            Older records
          </button>
          {["json", "csv"].map((f) => (
            <button
              disabled={!check?.valid || !check.sequence}
              key={f}
              onClick={() => download(f)}
            >
              Export {f.toUpperCase()}
            </button>
          ))}
        </div>
      </Card>
      {item && (
        <Card cl="replaySummary"
          title={
            "Replay #" + item.event.sequence + " · " + label(item.event.kind)
          }
          action={tag("HISTORICAL", "amber")}
        >
          <p>
            {item.event.timestamp.replace("T"," ").replace("+00:00"," UTC")} · Presentation #{item.presentation} · <span title={item.event.scenario}>{scenarioName(item.event.scenario)}</span> ·{" "}
            {clock(item.snapshot.simulation_time)} · Version{" "}
            {item.snapshot.state_version}
          </p>
          <p>
            <span title={item.event.selected}>{chosen ? "Selected option " + (index + 1) : item.event.selected ? "Selection recorded" : "No selection"}</span> · Reason{" "}
            {item.event.reason || "—"}
          </p>
          {(chosen ? [chosen] : options).map(o => (
            <div key={o.id}>
              <strong>{names.algorithm(o.source)}</strong>
              {o.windows?.map(w => <p key={w.resource + w.start}>{names.place(w.resource)} · {clock(w.start)} – {clock(w.end)}</p>)}
              <p>Presented plan · {duration(o.weighted,true)} weighted delay · {duration(o.total)} total · {o.verdict}</p>
              {o.affected?.length > 0 && <p>Affected trains: {names.explain(o.affected.join(", "))}</p>}
            </div>
          ))}
          <p>{item.snapshot.positions.length} trains · {item.snapshot.resources.filter(r=>r.count).length} occupied resources · {label(item.event.validation?.report?.verdict ?? item.event.validation?.failure ?? item.event.validation?.status ?? item.event.kind)}</p>
          {item.event.kind==="modified" && <p>Modified schedule · {duration(item.event.validation?.report?.metrics?.weighted_delay,true)} verified weighted delay</p>}
          {details("Technical details · Reconstructed twin", item.snapshot,names)}
          {details("Technical details · Presented evidence & decision", item.event,names)}
        </Card>
      )}
    </>
  );
}
