import { useState } from "react";
import { Card, Table } from "./panels";
import { num, tag } from "./shared";
import study from "../../../backend/experiments/phase17/analytics.json";

const units = {
  weighted: "Weighted delay (priority-hours)",
  total: "Total delay (hours)",
  seconds: "Planning time (s)",
  simulation: "Realized completion",
};

export default function FinalStudy() {
  const [metric, select] = useState("weighted");
  const sim = metric === "simulation";
  const rows = sim
    ? Object.entries(study.simulation).map(([name, [done, left]]) => [
        name, done, left,
      ])
    : Object.entries(study.plans)
        .map(([name, values]) => [name, values[metric] / (metric === "seconds" ? 1 : 3600)])
        .sort((a, b) => a[1] - b[1]);
  const max = sim ? rows[0][1] + rows[0][2] : Math.max(...rows.map((r) => r[1]));
  return (
    <Card title="Final evaluation" action={tag("PHASE 17 · SYNTHETIC")}>
      <div className="tools">
        {Object.entries(units).map(([key, label]) => (
          <button
            key={key}
            className={metric === key ? "" : "outline"}
            aria-pressed={metric === key}
            onClick={() => select(key)}
          >
            {label}
          </button>
        ))}
      </div>
      <p aria-live="polite">
        {sim
          ? "12 scenarios per strategy. Hidden disruptions become visible at onset. Each row covers " + max + " train journeys."
          : study.n + " matched snapshots · " + num(study.validated) +
            " options revalidated. Hybrid mean weighted delay was " +
            num(study.edd.pct) + "% lower than EDD."}
      </p>
      <Table
        heads={sim ? ["Strategy", "Completed", "Unfinished", "Coverage"] :
          ["Planner", "Mean", units[metric]]}
        rows={rows.map(([name, value, left]) => [
          name, num(value), ...(sim ? [num(left)] : []),
          <div className="plot" key={name} title={name + " · " + num(value) + (sim || metric==="seconds" ? "" : " · " + study.plans[name][metric] + (metric==="weighted" ? " priority-s" : " seconds"))}>
            <div style={{ width: (100 * value) / max + "%" }} />
          </div>,
        ])}
      />
      <p>
        {sim
          ? "Online dispatch uses EDD. Fixed and replan start with CP-SAT. Replanning allows one revision."
          : "MultiHint uses conventional hints with the same solver budget as Hybrid. Times include candidate preparation. Schedule estimates exclude execution shocks."}
      </p>
    </Card>
  );
}
