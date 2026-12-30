import { useState } from "react";
import { num, clock, label, tag, api } from "./shared";
import { Table, Card } from "./panels";
import Params from "./Block";
export default function Lab({ data, run, scope }) {
  const [rows, save] = useState([]),
    [idx, set] = useState(0),
    [step, seek] = useState(0);
  const row = rows[idx],
    events = row?.events ?? [],
    ev = events[step];
  const submit = (v) =>
    run("Running matched SimPy episodes", async () => {
      const x = await api("console/" + data.state.scenario_id + "/trial", {
        ...scope,
        ...v,
      });
      save(x);
      set(0);
      seek(Math.max(0, x[0].events.length - 1));
    });
  return (
    <>
      <Card title="Private simulation branch" action={tag("SIMPY • SYNTHETIC")}>
        <Params data={data} submit={submit} />
        <p>
          Compare against EDD, or FCFS when EDD is selected. Times are seconds
          from the scenario origin. The authoritative twin stays unchanged.
        </p>
      </Card>
      {row && (
        <>
          <Card title="Policy comparison">
            <Table
              heads={[
                "Policy",
                "Status",
                "Completed",
                "Weighted (priority-s)",
                "Delay (s)",
                "Trains/h",
                "Events",
              ]}
              rows={rows.map((r, i) => [
                <button
                  key={i}
                  className={i === idx ? "" : "outline"}
                  onClick={() => {
                    set(i);
                    seek(Math.max(0, r.events.length - 1));
                  }}
                >
                  {r.policy}
                </button>,
                r.status + " " + (r.reason || ""),
                r.metrics.completed + "/" + data.scenario.trains.length,
                num(r.metrics.weighted),
                num(r.metrics.total),
                num(r.metrics.throughput),
                r.events.length,
              ])}
            />
          </Card>
          <Card
            title={row.policy + " / Event playback"}
            action={tag(clock(ev?.time))}
          >
            <input
              aria-label="Simulation event"
              title="Replay up to this simulation event"
              type="range"
              min="0"
              max={Math.max(0, events.length - 1)}
              value={step}
              onChange={(e) => seek(Number(e.target.value))}
            />
            <p>
              Event {ev ? step + 1 : 0} of {events.length} ·{" "}
              {
                new Set(
                  events
                    .slice(0, step + 1)
                    .filter((e) => e.kind === "complete")
                    .map((e) => e.payload?.train_id),
                ).size
              }{" "}
              simulated completions since branch start
            </p>
            <Table
              heads={["Time", "Train", "Event", "Resource"]}
              rows={events
                .slice(0, step + 1)
                .reverse()
                .map((e) => [
                  clock(e.time),
                  e.payload?.train_id,
                  label(e.kind),
                  e.payload?.resource_id,
                ])}
            />
          </Card>
        </>
      )}
    </>
  );
}
