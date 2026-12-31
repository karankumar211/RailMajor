import { useNames } from "./shared";
import { useState } from "react";
import { ChevronRight } from "lucide-react";
import { clock, label, tag } from "./shared";
import Timeline from "./Timeline";
import { Card } from "./panels";
import Network from "./Network";
export default function Conflicts({ data }) {
  const names = useNames(data.scenario);
  const [idx, set] = useState(0),
    [filter, choose] = useState("");
  const list = data.conflicts.filter((c) => !filter || c.kind === filter),
    c = list[idx];
  return (
    <>
      <Network key={c?.conflict_id} data={data} focus={c} />
      <div className="split conflictLayout">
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
                {tag("Level " + x.severity, "amber")}
                <div>
                  {label(x.kind)}
                  <p>
                    {names.place(x.resource)} · {clock(x.start)}
                  </p>
                </div>
                <ChevronRight />
              </button>
            ))}
          </div>
        </Card>
        {c && <Timeline scenario={data.scenario} conflict={c} findings={data.conflicts} />}
      </div>
    </>
  );
}
