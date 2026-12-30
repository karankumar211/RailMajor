import { useState, useEffect } from "react";
import { num, clock, tag, api } from "./shared";
import { Table, Card } from "./panels";
import FinalStudy from "./FinalStudy";
export default function Research({ data, scope, run, analytics }) {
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
      Promise.all(
        data.entries.map(async (e) => {
          const r = await api(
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
          return r.predictions[0];
        }),
      )
        .then((v) => {
          if (active) show(v);
        })
        .catch((e) => fail(e.message));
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
    run("Running research inference", async () =>
      result(
        await api("scenarios/" + data.state.scenario_id + "/" + path, scope),
      ),
    );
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
                {chart.name} · {chart.unit}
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
                  chart.unit,
                  "Relative to largest value",
                ]}
                rows={values.map(([name, v]) => [
                  name,
                  num(v),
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
        action={tag("EDD · ENTRY SNAPSHOTS")}
      >
        {data.entries.length ? (
          <Table
            heads={[
              "Train",
              "Entry",
              "ETA",
              "90% arrival interval",
              "Model",
              "Status",
            ]}
            rows={eta.map((r) => [
              r.train,
              clock(r.at),
              clock(r.predicted_arrival),
              r.intervals?.["90"]?.map((x) => clock(x + r.at)).join(" – "),
              r.model,
              r.status,
            ])}
          />
        ) : (
          <p>
            Choose the rolling scenario to inspect actual block-entry forecasts.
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
            rows={["ETA", "GNN", "Masked PPO"].map((name, i) => [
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
              Run GNN
            </button>
            <button onClick={() => infer("rl/proposal")}>Run PPO</button>
          </div>
          <p>
            Use an initial snapshot for research inference. Proposals have no
            operational authority.
          </p>
          {output && (
            <details open>
              <summary>Research output</summary>
              <pre>{JSON.stringify(output, null, 2)}</pre>
            </details>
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
                PPO had higher weighted delay than EDD ({num(ppo.values.PPO)} vs{" "}
                {num(ppo.values.EDD)} priority-s). Both remain experimental.
              </p>
            </>
          )}
        </Card>
      </div>
    </>
  );
}
