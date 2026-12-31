import { duration } from "./presentation.mjs";
import { direction } from "./names.mjs";
import { useNames } from "./shared";
import { useState } from "react";
import {
  ArrowRight,
  TrainFront,
  Route,
  TriangleAlert,
  Activity,
  ShieldCheck,
} from "lucide-react";
import { clock, label, tag } from "./shared";
import { Table, Card, Stats } from "./panels";
import Network from "./Network";
export default function Overview({ data, go, answer, generate }) {
  const { scenario: s, state: st, conflicts } = data,
    top = answer?.presented.options.reduce((a,b)=>!a || b.weighted<a.weighted ? b : a,null);
  const names = useNames(s);
  const occupied = st.resources.filter((r) => r.count),
    closed = st.resources.filter((r) => !r.available && !r.count);
  const [filter, set] = useState("");
  return (
    <>
      <Stats
        values={[
          ["Scheduled trains", s.trains.length, TrainFront, "blue"],
          ["Occupied resources", occupied.length, Route, "green"],
          ["Conflict findings", conflicts.length, TriangleAlert, "orange"],
          ["Unavailable · empty", closed.length, Activity, "purple"],
        ]}
      />
      <Network data={data} />
      <div className="split">
        <Card
          title="Conflict watch"
          action={
            <button className="link" onClick={() => go(1)}>
              Inspect all <ArrowRight />
            </button>
          }
        >
          <Table
            heads={["Severity", "Resource", "Finding", "Start"]}
            rows={conflicts
              .slice(0, 4)
              .map((c) => [
                tag("Level " + c.severity, "amber"),
                names.place(c.resource),
                label(c.kind),
                clock(c.start),
              ])}
          />
        </Card>
        <Card
          title="Validated options"
          action={<ShieldCheck color="var(--rail)" />}
        >
          {top ? (
            <>
              <h3>
                {names.algorithm(top.source)} · {duration(top.weighted,true)}
              </h3>
              <p>Lowest validated weighted delay among the displayed alternatives.</p>
              <button onClick={() => go(2)}>
                Review {answer.presented.options.length} options <ArrowRight />
              </button>
            </>
          ) : (
            <>
              <p>
                Compare conventional dispatch and constraint solver schedules against the
                independent validator for this snapshot.
              </p>
              <button onClick={generate}>
                Generate options <ArrowRight />
              </button>
            </>
          )}
        </Card>
      </div>
      <Card
        title="Train register"
        action={
          <input
            placeholder="Filter train or status"
            aria-label="Filter trains"
            onChange={(e) => set(e.target.value.toLowerCase())}
          />
        }
      >
        <Table
          heads={[
            "Train",
            "Service",
            "Direction",
            "Status",
            "Resource / next",
            "Delay",
          ]}
          rows={st.positions
            .filter((p) =>
              JSON.stringify([p.train_id, names.train(p.train_id), label(p.lifecycle), p.lifecycle])
                .toLowerCase()
                .includes(filter),
            )
            .map((p) => {
              const t = s.trains.find((x) => x.id === p.train_id);
              return [
                <span key={p.train_id} title={p.train_id}>{names.number(p.train_id)}</span>,
                t.name,
                direction(t.direction),
                tag(
                  label(p.lifecycle),
                  p.lifecycle === "RUNNING" ? "green" : "",
                ),
                names.place(p.resource_id || p.next_resource),
                duration(p.delay),
              ];
            })}
        />
      </Card>
      <Card title="Occupied & unavailable resources">
        <Table
          heads={["Resource", "Occupied", "Capacity", "Restrictions"]}
          rows={[...occupied, ...closed].map((r) => [
            names.place(r.resource_id),
            r.count,
            r.effective_capacity,
            r.disruptions.map(names.resource).join(", ") || "—",
          ])}
        />
      </Card>
    </>
  );
}
