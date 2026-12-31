import { duration } from "./presentation.mjs";
import { method } from "./names.mjs";
import { useState } from "react";
import { useNames } from "./shared";
import { ArrowRight } from "lucide-react";

function Block({ data, initial }) {
  const names = useNames(data.scenario);
  const [block, choose] = useState(() =>
    initial ?? data.scenario.arcs.find(a => a.source === "GZB" && a.target === "ALJN")?.block ?? names.blocks[0]
  );
  return (
    <label>
      Block
      <select
        name="block"
        value={block}
        title={names.resource(block) + " · " + block}
        onChange={e => choose(e.target.value)}
      >
        {names.blocks.map(id => (
          <option key={id} value={id} title={id}>{names.resource(id)}</option>
        ))}
      </select>
      <span className="blockCaption">{names.place(block)}</span>
    </label>
  );
}
function Field({ name, title, value, min = 1, max = 86400 }) {
  const [amount, update] = useState(value);
  return (
    <label>
      {title}{name === "duration" && Number.isFinite(amount) ? " · "+duration(amount) : ""}
      <input
        type="number"
        name={name}
        min={min}
        max={max}
        required
        defaultValue={value}
        onChange={e=>update(e.target.valueAsNumber)}
      />
    </label>
  );
}
export default function Params({ work, data, submit, onEdit, initial }) {
  const [problem, explain] = useState("");
  return (
    <form
      className="params"
      onChange={()=>{explain("");onEdit?.();}}
      onSubmit={(e) => {
        e.preventDefault();
        const v = Object.fromEntries(new FormData(e.target));
        for (const k of ["duration", "start", "latest", "priority"])
          if (k in v) v[k] = Number(v[k]);
        if (work && v.start+v.duration>v.latest) {
          explain("The closure cannot fit. Allow enough time between the earliest start and latest finish for the full duration.");
          return;
        }
        submit(v);
      }}
    >
      {!work && (
        <>
          <label>
            Policy
            <select name="policy">
              {["EDD", "STATIC", "FCFS", "AGING", "DELAY"].map((x) => (
                <option key={x} value={x} title={x}>{method(x)}</option>
              ))}
            </select>
          </label>
          <label>
            Disruption
            <select name="kind">
              <option value="track_closure">Full closure</option>
              <option value="weather">Weather +50% runtime</option>
              <option value="none">None</option>
            </select>
          </label>
        </>
      )}
      <Block data={data} initial={initial?.block}/>
      <Field
        name="start"
        title={work ? "Earliest (s)" : "Start (s)"}
        value={initial?.start ?? Math.max(1200, data.state.simulation_time)}
        min={data.state.simulation_time}
      />
      {work && (
        <>
          <Field name="latest" title="Latest finish (s)" value={initial?.latest ?? 18000} />
          <Field name="priority" title="Priority" value={initial?.priority ?? 3} max={100} />
        </>
      )}
      <Field name="duration" title="Duration (s)" value={initial?.duration ?? 1800} />
      {problem && <p role="alert">{problem}</p>}
      <button>
        {work ? "Plan closure" : "Compare policies"} <ArrowRight />
      </button>
    </form>
  );
}
