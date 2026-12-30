import { useState } from "react";
import { num, clock, label, tag, details } from "./shared";
import { Table, Card } from "./panels";
export default function Options({ answer, work, run, record }) {
  const [edit, set] = useState(null),
    [reason, explain] = useState(""),
    [plan, change] = useState("");
  const [receipt, save] = useState(null);
  if (!answer) return <p>No options displayed for this snapshot.</p>;
  const items = answer.presented.options;
  const windows = items.flatMap((o) => o.windows || []);
  const begin =
    Math.floor(Math.min(...windows.map((w) => w.start)) / 3600) * 3600;
  const finish =
    Math.ceil(Math.max(...windows.map((w) => w.end)) / 3600) * 3600;
  function decide(o, action) {
    run("Verifying and recording decision", async () => {
      const q = { display: answer.sequence, selected: o.id, action };
      if (action === "modified") {
        q.reason = reason;
        try {
          q.plan = JSON.parse(plan);
        } catch {
          throw Error(
            "The edited schedule is not valid JSON. Check your changes or reload an option.",
          );
        }
      }
      const r = await record(q);
      save(r);
      requestAnimationFrame(() =>
        document
          .querySelector(".success")
          ?.scrollIntoView({ block: "nearest" }),
      );
      set(null);
    });
  }
  return (
    <>
      {receipt && (
        <p className="success" role="status">
          Audit #{receipt.sequence} · {label(receipt.kind)} ·{" "}
          {receipt.selected.slice(0, 10)} · Advisory decision recorded
        </p>
      )}
      <Card
        title="Schedule comparison"
        action={tag("Presentation #" + answer.sequence)}
      >
        <Table
          heads={[
            "Option",
            "Weighted (priority-s)",
            "Total (s)",
            "Affected",
            "Throughput / h",
            "CP-SAT",
            "Verdict",
          ]}
          rows={items.map((o, i) => [
            i + 1 + " / " + o.source,
            num(o.weighted),
            num(o.total),
            o.affected?.length,
            num(o.throughput_per_hour ?? o.throughput),
            label(o.solver_status),
            o.verdict,
          ])}
        />
      </Card>
      <div className="options">
        {items.map((o, i) => (
          <Card
            key={o.id}
            title={"0" + (i + 1) + " / " + o.source}
            action={tag(o.verdict, "green")}
          >
            <small>WEIGHTED DELAY</small>
            <h3 className="objective">
              {num(o.weighted)} <small>priority-s</small>
            </h3>
            <p>
              Total delay {num(o.total)} s · {o.affected?.length ?? "—"}{" "}
              affected
            </p>
            {work ? (
              o.windows.map((w) => (
                <div key={w.request}>
                  <strong>{w.resource}</strong>
                  <div className="axis">
                    <span>{clock(begin)}</span>
                    <span>{clock(finish)}</span>
                  </div>
                  <div
                    className="timeline"
                    title={
                      w.resource + " · " + clock(w.start) + " · " + clock(w.end)
                    }
                  >
                    <div
                      style={{
                        left:
                          (100 * (w.start - begin)) / (finish - begin) + "%",
                        width: (100 * w.duration) / (finish - begin) + "%",
                      }}
                    />
                  </div>
                  {clock(w.start)} – {clock(w.end)} · {w.duration} s
                </div>
              ))
            ) : (
              <p>Improvement vs EDD · {num(o.improvement_vs_edd)} priority-s</p>
            )}
            {work && (
              <p>
                Additional cost {num(o.additional_weighted)} priority-s ·{" "}
                {o.completed}/{o.roster} completed
              </p>
            )}
            <p>{o.explanation}</p>
            <p>
              CP-SAT {label(o.solver_status)} ·{" "}
              {num(o.throughput_per_hour ?? o.throughput)} trains/h
            </p>
            {details("Affected trains & impact", {
              trains: o.affected,
              delay_seconds: o.predicted_delay_seconds ?? o.delays,
              changes: o.changes,
              limitations: o.limitations,
              validation: o.validation_id,
              snapshot: o.snapshot,
              solver_gap: o.relative_gap ?? o.solver_gap,
            })}
            <div className="tools">
              {work ? (
                <button onClick={() => decide(o, "maintenance_reviewed")}>
                  Record review
                </button>
              ) : (
                <>
                  <button onClick={() => decide(o, "accepted")}>Accept</button>
                  <button
                    className="outline"
                    onClick={() => decide(o, "rejected")}
                  >
                    Reject
                  </button>
                  <button
                    className="outline"
                    onClick={() => {
                      set(o);
                      requestAnimationFrame(() =>
                        document.querySelector("textarea")?.focus(),
                      );
                      change(JSON.stringify(o.plan, null, 2));
                      explain("");
                    }}
                  >
                    Modify
                  </button>
                </>
              )}
            </div>
          </Card>
        ))}
      </div>
      {edit && (
        <Card title="Modify dispatch plan">
          <p>
            Edit the full schedule or use a validated alternative as your
            starting point. The server will recompute the objective and verify
            the plan.
          </p>
          <div className="tools">
            {items.map((o, i) => (
              <button
                className="outline"
                key={o.id}
                onClick={() => change(JSON.stringify(o.plan, null, 2))}
              >
                Load option {i + 1}
              </button>
            ))}
          </div>
          <textarea
            aria-label="Dispatch plan JSON"
            rows={12}
            value={plan}
            onChange={(e) => change(e.target.value)}
          />
          <label>
            Override reason
            <input
              maxLength="1000"
              value={reason}
              onChange={(e) => explain(e.target.value)}
            />
          </label>
          <div className="tools">
            <button
              disabled={!reason.trim()}
              onClick={() => decide(edit, "modified")}
            >
              Validate & record
            </button>
            <button className="outline" onClick={() => set(null)}>
              Cancel
            </button>
          </div>
        </Card>
      )}
    </>
  );
}
