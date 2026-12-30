import { useState, useEffect } from "react";
import { clock, label, tag, details, api } from "./shared";
import { Table, Card } from "./panels";
export default function Archive({ run }) {
  const [stack, move] = useState([0]),
    [list, save] = useState(null),
    [check, set] = useState(null),
    [item, view] = useState(null),
    [err, fail] = useState("");
  const [filter, search] = useState("");
  const cursor = stack.at(-1);
  useEffect(() => {
    let live = true;
    Promise.all([
      api("audit/history?limit=6&after=" + cursor),
      api("audit/verify"),
    ])
      .then(([l, v]) => {
        if (live) {
          save(l);
          set(v);
        }
      })
      .catch((e) => fail(e.message));
    return () => {
      live = false;
    };
  }, [cursor]);
  function download(format) {
    run("Verifying and exporting evidence", async () => {
      const parts = [];
      let n = 0;
      while (n < check.sequence) {
        const res = await api(
          "audit/export/" +
            format +
            "?after=" +
            n +
            "&limit=" +
            Math.min(10, check.sequence - n),
          null,
          null,
          true,
        );
        if (format === "csv") {
          const text = await res.text();
          parts.push(n ? text.slice(text.indexOf("\n") + 1) : text);
        } else parts.push(...(await res.json()));
        n += 10;
      }
      const url = URL.createObjectURL(
        new Blob(format === "csv" ? parts : [JSON.stringify(parts)]),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = "railopt-audit." + format;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    });
  }
  return (
    <>
      {err && <p role="alert">{err}</p>}
      <Card
        title="Append-only decision ledger"
        action={
          check &&
          tag(
            check.valid ? "CHAIN VERIFIED" : "INTEGRITY FAILURE",
            check.valid ? "green" : "amber",
          )
        }
      >
        {check && (
          <>
            <p>
              {check.sequence} events · SHA-256 ·{" "}
              {check.anchored
                ? "External checkpoint"
                : "Internal consistency only • no trusted checkpoint"}{" "}
            </p>
            {!check.valid && details("Chain errors", check.errors)}
          </>
        )}
        <label>
          Filter this page
          <input
            type="search"
            value={filter}
            placeholder="Controller, scenario or event"
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <Table
          heads={["#", "UTC", "Controller ID", "Scenario", "Event", "Evidence"]}
          rows={(list?.events || [])
            .filter((e) =>
              [e.controller, e.scenario, label(e.kind)]
                .join(" ")
                .toLowerCase()
                .includes(filter.toLowerCase()),
            )
            .map((e) => [
              e.sequence,
              e.timestamp.slice(0, 19).replace("T", " "),
              e.controller,
              e.scenario,
              tag(label(e.kind)),
              <button
                key={e.sequence}
                className="outline"
                onClick={() =>
                  run("Reconstructing snapshot", async () =>
                    view(await api("audit/replay/" + e.sequence)),
                  )
                }
              >
                Replay
              </button>,
            ])}
        />
        <div className="tools">
          <button
            className="outline"
            disabled={stack.length === 1}
            onClick={() => move(stack.slice(0, -1))}
          >
            Previous
          </button>
          <button
            className="outline"
            disabled={!list?.next_after}
            onClick={() => move([...stack, list.next_after])}
          >
            Next
          </button>
          {["json", "csv"].map((f) => (
            <button
              disabled={!check?.valid || !check.sequence}
              key={f}
              onClick={() => download(f)}
            >
              Export {f.toUpperCase()}
            </button>
          ))}
        </div>
      </Card>
      {item && (
        <Card
          title={
            "Replay #" + item.event.sequence + " · " + label(item.event.kind)
          }
          action={tag("HISTORICAL", "amber")}
        >
          <p>
            Presentation #{item.presentation} · {item.event.scenario} ·{" "}
            {clock(item.snapshot.simulation_time)} · Version{" "}
            {item.snapshot.state_version}
          </p>
          <p>
            Selected {item.event.selected || "—"} · Reason{" "}
            {item.event.reason || "—"}
          </p>
          {details("Reconstructed twin", item.snapshot)}
          {details("Presented evidence & decision", item.event)}
        </Card>
      )}
    </>
  );
}
