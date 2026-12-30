import { ArrowRight } from "lucide-react";

function Block({ data }) {
  return (
    <label>
      Block
      <select
        name="block"
        defaultValue={
          data.scenario.arcs.find(
            (a) => a.source === "GZB" && a.target === "ALJN",
          )?.block
        }
      >
        {data.scenario.arcs.map((a) => (
          <option key={a.id}>{a.block}</option>
        ))}
      </select>
    </label>
  );
}
function Field({ name, title, value, min = 1, max = 86400 }) {
  return (
    <label>
      {title}
      <input
        type="number"
        name={name}
        min={min}
        max={max}
        required
        defaultValue={value}
      />
    </label>
  );
}
export default function Params({ work, data, submit }) {
  return (
    <form
      className="params"
      onSubmit={(e) => {
        e.preventDefault();
        const v = Object.fromEntries(new FormData(e.target));
        for (const k of ["duration", "start", "latest", "priority"])
          if (k in v) v[k] = Number(v[k]);
        submit(v);
      }}
    >
      {!work && (
        <>
          <label>
            Policy
            <select name="policy">
              {["EDD", "STATIC", "FCFS", "AGING", "DELAY"].map((x) => (
                <option key={x}>{x}</option>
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
      <Block data={data} />
      <Field
        name="start"
        title={work ? "Earliest (s)" : "Start (s)"}
        value={Math.max(1200, data.state.simulation_time)}
        min={data.state.simulation_time}
      />
      {work && (
        <>
          <Field name="latest" title="Latest finish (s)" value={18000} />
          <Field name="priority" title="Priority" value={3} max={100} />
        </>
      )}
      <Field name="duration" title="Duration (s)" value={1800} />
      <button>
        {work ? "Plan closure" : "Compare policies"} <ArrowRight />
      </button>
    </form>
  );
}
