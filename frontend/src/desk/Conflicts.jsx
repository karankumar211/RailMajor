import { useState } from "react";
import { ChevronRight } from "lucide-react";
import { num, clock, label, tag, details } from "./shared";
import { Table, Card } from "./panels";
import Network from "./Network";
export default function Conflicts({ data }) {
  const [idx, set] = useState(0),
    [filter, choose] = useState("");
  const list = data.conflicts.filter((c) => !filter || c.kind === filter),
    c = list[idx];
  return (
    <>
      <Network key={c?.conflict_id} data={data} focus={c} />
      <div className="split">
        <Card
          title={list.length + " findings"}
          action={
            <select
              aria-label="Conflict type"
              onChange={(e) => {
                choose(e.target.value);
                set(0);
              }}
            >
              <option value="">All types</option>
              {[...new Set(data.conflicts.map((x) => x.kind))].map((x) => (
                <option key={x} value={x}>
                  {label(x)}
                </option>
              ))}
            </select>
          }
        >
          <div className="choices">
            {list.map((x, i) => (
              <button
                key={x.conflict_id}
                className={idx === i ? "chosen" : ""}
                onClick={() => set(i)}
              >
                {tag("S" + x.severity, "amber")}
                <div>
                  {label(x.kind)}
                  <p>
                    {x.resource} · {clock(x.start)}
                  </p>
                </div>
                <ChevronRight />
              </button>
            ))}
          </div>
        </Card>
        {c && (
          <Card title="Conflict evidence" action={tag(c.source)}>
            <h3>{c.resource}</h3>
            <p>{c.explanation}</p>
            <p>{c.train_ids.join(" · ")}</p>
            <Table
              heads={["Train", "Entry", "Exit / estimate"]}
              rows={c.evidence.map((u) => [
                u.train,
                clock(u.start),
                clock(u.end ?? u.estimate),
              ])}
            />
            <p>
              Required {c.required} · Observed {c.value} · Headway deficit{" "}
              {num(c.headway_deficit)} s · Capacity excess{" "}
              {num(c.capacity_excess)}
            </p>
            {details("Evidence & assumptions", c)}
          </Card>
        )}
      </div>
    </>
  );
}
