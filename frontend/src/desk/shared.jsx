import { useMemo } from "react";
import Evidence from "./Evidence";
import { method, scenarioNames } from "./names.mjs";
const num = (x) =>
  x == null
    ? "—"
    : Number(x).toLocaleString("en-US", { maximumFractionDigits: 2 });
const clock = (x) =>
  x == null
    ? "—"
    : [Math.floor(x / 3600), Math.floor(x / 60) % 60, Math.floor(x) % 60]
        .map((n) => String(n).padStart(2, "0"))
        .join(":");
const label = (x) =>
  String(x ?? "—")
    .replaceAll("_", " ")
    .toLowerCase();
const tag = (t, cl = "") => <span className={"pill " + cl}>{t}</span>;
const uid = () => crypto.randomUUID();
const details = (title, obj, names) => (
  <Evidence title={title.startsWith("Technical details") ? title : "Technical details · "+title} value={obj} names={names}/>
);

async function api(path, body, key, raw = false) {
  const headers = { "Content-Type": "application/json" };
  if (key) headers["Idempotency-Key"] = key;
  const token = sessionStorage.getItem("rail16");
  if (token) headers.Authorization = "Bearer " + token;
  let r;
  try {
    r = await fetch("/api/v1/" + path, {
      headers,
      method: body ? "POST" : "GET",
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(120000),
    });
  } catch {
    throw Error(
      "Backend unreachable or timed out. Check the gateway and audit history before retrying.",
    );
  }
  if (raw && r.ok) return r;
  const x = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (r.status === 401 && token) {
      sessionStorage.removeItem("rail16");
      window.dispatchEvent(new Event("expired"));
    }
    const reason = {
      stale_rejection: "Stale snapshot. Refresh and regenerate.",
      validation_failure:
        "No eligible plan. Check constraints and validation evidence.",
    }[x.kind];
    const failure = Error(
      reason
        ? reason +
            " Audit #" +
            x.sequence +
            " " +
            (x.validation?.failure || x.presented?.status || "")
        : Array.isArray(x.detail)
          ? x.detail.map((e) => e.msg).join(" • ")
          : x.detail || "Request failed (" + r.status + ")",
    );
    failure.status = r.status;
    throw failure;
  }
  return x;
}

export { num, clock, label, tag, uid, details, api };

export function useNames(scenario) {
  return useMemo(() => {
    const names = scenarioNames(scenario);
    const show = fn => id => <span className="railName" title={id}>{fn(id)}</span>;
    return { ...names, place: show(names.resource), service: show(names.train),
      explain: show(names.text), algorithm: show(method) };
  }, [scenario]);
}
