import { duration } from "./presentation.mjs";
import { method } from "./names.mjs";
import { details, label } from "./shared";
import { useNames } from "./shared";
import { useState, useEffect } from "react";
import { num, clock, tag, api } from "./shared";
import { Table, Card } from "./panels";
import FinalStudy from "./FinalStudy";
export default function Research({ data, scope, run, analytics }) {
  const names = useNames(data.scenario);
  const [models, store] = useState([]),
    [eta, show] = useState([]),
    [report, save] = useState(null),
    [index, set] = useState(0),
    [output, result] = useState(null);
  const [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    api("console/research")
      .then((r) => {
        if (active) save(r);
      })
      .catch((e) => fail(e.message));
    if (!analytics) {
      Promise.all(
        ["prediction", "graph-learning", "rl"].map((k) =>
          api(k + "/models").catch(() => null),
        ),
      ).then((r) => {
        if (active) store(r);
      });
      async function loadForecasts() {
        const rows = [];
        for (const e of data.entries) {
          if (!active) return;
          const request = () => api(
            "scenarios/" + data.state.scenario_id + "/prediction/eta",
            {
              version: e.version,
              snapshot: e.snapshot,
              historical: e.version !== scope.version,
              item: {
                train: e.train,
                index: e.index,
                policy: "EDD",
                task: "runtime",
              },
            },
          );
          for (let attempt=0; active; attempt++) {
            try {
              const r = await request();
              rows.push(r.predictions[0]);
              break;
            } catch (err) {
              if (err.status !== 429 || attempt >= 3) {
                rows.push({train:e.train, status:"Unavailable", diagnostics:[err.message]});
                break;
              }
              await new Promise(resolve=>setTimeout(resolve,500*(attempt+1)));
            }
          }
          if (active) show([...rows]);
        }
      }
      loadForecasts();
    }
    return () => {
      active = false;
    };
  }, [data, analytics, scope.version]);
  const chart = report?.charts[index],
    values = Object.entries(chart?.values || {})
      .filter(([, x]) => Number.isFinite(x))
      .sort((a, b) => b[1] - a[1]);
  const infer = (path) =>
    run("Running research inference", async () => {
      result(null);
      result(await api("scenarios/" + data.state.scenario_id + "/" + path, scope));
    });
  if (analytics)
    return (
      <>
        {error && <p role="alert">{error}</p>}
        <FinalStudy />
        <Card
          title="Measured experiments"
          action={tag("ARCHIVED • NOT LIVE", "amber")}
        >
          <div className="tools">
            {report?.charts.map((c, i) => (
              <button
                key={c.name}
                className={index === i ? "" : "outline"}
                aria-pressed={index === i}
                onClick={() => set(i)}
              >
                {c.name}
              </button>
            ))}
          </div>
          {chart ? (
            <>
              <h3>
                {chart.name} · {chart.unit==="priority-s"?"priority-hours":chart.unit}
              </h3>
              <p>
                Phase {chart.source} · Compare within this study only.{" "}
                {chart.name === "Maintenance"
                  ? "Reference excludes new work."
                  : ""}
              </p>
              <Table
                heads={[
                  "Method / sample",
                  chart.unit==="priority-s"?"Priority-hours":chart.unit,
                  "Relative to largest value",
                ]}
                rows={values.map(([name, v]) => [
                  name,
                  num(chart.unit==="priority-s" ? v/3600 : v),
                  <div
                    title={name + " " + v}
                    className="plot"
                    key={chart.name + name}
                  >
                    <div
                      style={{ width: (v / (values[0][1] || 1)) * 100 + "%" }}
                    />
                  </div>,
                ])}
              />
            </>
          ) : (
            <p>Loading results…</p>
          )}
        </Card>
      </>
    );
  const g = report?.charts.find((c) => c.name === "Precedence"),
    ppo = report?.charts.find((c) => c.name === "Masked PPO");
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <Card
        title="Block arrival forecasts"
        action={tag("EARLIEST DUE DATE · ENTRY SNAPSHOTS")}
      >
        {eta.length < data.entries.length && <p role="status">Loading forecasts · {eta.length} of {data.entries.length} ready</p>}
        {data.entries.length ? eta.length > 0 && (
          <Table
            heads={[
              "Train",
              "Entry",
              "Estimated arrival",
              "90% arrival interval",
              "Model",
              "Status",
            ]}
            rows={eta.map((r) => [
              names.service(r.train),
              clock(r.at),
              clock(r.predicted_arrival),
              r.intervals?.["90"]?.map((x) => clock(x + r.at)).join(" – "),
              r.model,
              <span key={r.train}>{r.status==="ML" ? "Machine learning" : label(r.status)}{r.diagnostics?.length ? " · "+r.diagnostics.map(label).join(", ") : ""}</span>,
            ])}
          />
        ) : (
          <p>
            Choose Trains already in motion to inspect actual block-entry forecasts.
          </p>
        )}
        <p>
          Elapsed scenario time · Earlier entries are historical. Forecasts
          require an observed block entry.
        </p>
      </Card>
      <div className="split">
        <Card title="Model registry">
          <Table
            heads={["Model", "Registry"]}
            rows={["Arrival forecast", "Graph neural network", "Masked policy"].map((name, i) => [
              name,
              models.length
                ? (models[i]?.id ??
                  (models[i]?.runtime?.active
                    ? "Runtime active"
                    : "Unavailable"))
                : "Checking…",
            ])}
          />
          <div className="tools">
            <button onClick={() => infer("graph-learning/precedence")}>
              Run graph model
            </button>
            <button disabled={scope.version!==1 || data.state.simulation_time!==0}
              onClick={() => infer("rl/proposal")}>Run policy model</button>
          </div>
          <p>
            The policy model requires a starting snapshot. Choose Normal operations to run it. Proposals have no
            operational authority.
          </p>
          {output && (
            <div>
              <h3>{output.plan || output.predictions ? "Research proposal · advisory only" : "No research proposal available"}</h3>
              <p>{output.predictions ? "Graph neural network · suggested train order" : output.method==="MaskedPPO" ? "Learned dispatch policy (Masked PPO)" : method(output.method)}
                {output.validation && " · "+output.validation}
                {output.weighted != null && " · "+duration(output.weighted,true)}
                {output.seconds != null && " · "+num(output.seconds)+" s computation"}</p>
              {output.fallback_reason && <p>Fallback reason · {output.fallback_reason}</p>}
              {output.diagnostic && <p>{output.diagnostic}</p>}
              {output.predictions && <Table heads={["Shared resource","Pair","Suggested first","Method"]} rows={output.predictions.map(r=>{
                const [a,b,resource]=r.key;
                const ids=[output.trains[a],output.trains[b]];
                return [names.place(output.resources[resource-output.trains.length]),names.explain(ids.join(", ")),names.service(ids[r.a_first?0:1]),r.abstained ? "Earliest due date · "+label(r.reason) : "Graph model"];
              })}/>}
              {output.plan && <Table heads={["Train","Last planned stop","Arrival"]} rows={output.plan.trains.map(t=>{
                const last=t.planned_stops.at(-1);
                return [names.service(t.train_id),names.place(last?.platform),clock(last?.arrival)];
              })}/>}
              {details("Technical details",output,names)}
            </div>
          )}
        </Card>
        <Card
          title="Locked research findings"
          action={tag("ARCHIVED", "amber")}
        >
          {g && (
            <>
              <h3>
                {num(Math.max(...Object.values(g.values)))}% best precedence
                accuracy
              </h3>
              <p>
                Classification accuracy did not translate into stronger GNN
                dispatch schedules.
              </p>
              <h3>{report.illegal} illegal PPO selections</h3>
              <p>
                The learned policy (PPO) had higher weighted delay than earliest due date (EDD) ({duration(ppo.values.PPO,true)} vs{" "}
                {duration(ppo.values.EDD,true)}). Both remain experimental.
              </p>
            </>
          )}
        </Card>
      </div>
    </>
  );
}
