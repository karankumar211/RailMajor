import StationGroups from "./StationGroups";
import { direction } from "./names.mjs";
import { duration } from "./presentation.mjs";
import { useNames } from "./shared";
import { useState, useRef } from "react";
import { label } from "./shared";
import { Card } from "./panels";
export default function Network({ data, focus }) {
  const { scenario: s, state: st } = data;
  const names = useNames(s);
  const coords = Object.fromEntries(
    s.stations.map(({ id }, i) => [
      id,
      id === "MB" ? [268, 44] : id === "AF" ? [550, 233] : [58 + i * 100, 138],
    ]),
  );
  const states = Object.fromEntries(
    st.resources.map((r) => [r.resource_id, r]),
  );
  const [selected, select] = useState(null);
  const hot = new Set(focus?.train_ids || []);
  const [zoom, scale] = useState(1);
  const [train, track] = useState("");
  const viewport = useRef(null),
    drag = useRef(null);
  function resize(n) {
    const box = viewport.current;
    const ratio = n / zoom;
    const center = [
      (box.scrollLeft + box.clientWidth / 2) * ratio,
      (box.scrollTop + box.clientHeight / 2) * ratio,
    ];
    scale(n);
    requestAnimationFrame(() =>
      box.scrollTo(
        center[0] - box.clientWidth / 2,
        center[1] - box.clientHeight / 2,
      ),
    );
  }
  const pick = (r) => {
    if (!drag.current?.moved) {
      select(r);
      track(r.occupants[0]?.train_id || "");
    }
  };
  const pos = st.positions.find((p) => p.train_id === train);
  const service = s.trains.find(t => t.id === train);
  const stationId = pos?.lifecycle === "NOT_RELEASED" ? service.origin :
    pos?.lifecycle === "COMPLETED" ? service.destination :
    s.resources.find(r => r.id === pos?.resource_id)?.station;
  const active = selected?.resource_id || focus?.resource;
  const resource = states[active];

  function inspectTrain(id) {
    const t = st.positions.find((p) => p.train_id === id);
    const resourceId = t?.resource_id;
    const info = s.trains.find(x => x.id === id);
    track(id);
    select(states[resourceId]);
    const arc = s.arcs.find((a) => a.block === resourceId);
    const station = s.resources.find((r) => r.id === resourceId)?.station ??
      (t?.lifecycle === "COMPLETED" ? info?.destination : info?.origin);
    const xy = arc
      ? coords[arc.source].map((v, i) => (v + coords[arc.target][i]) / 2)
      : coords[station];
    if (xy) {
      const el = viewport.current;
      el.scrollTo(
        (xy[0] * el.scrollWidth) / 916 - el.clientWidth / 2,
        (xy[1] * el.scrollHeight) / 280 - el.clientHeight / 2,
      );
    }
  }
  const marks = [];
  const drawn = new Set();
  return (
    <Card
      title="Corridor schematic"
      action={
        <div className="mapTools">
          <select
            aria-label="Inspect train"
            value={train}
            onChange={(e) => inspectTrain(e.target.value)}
          >
            <option value="">Select train</option>
            {st.positions.map((t) => (
              <option key={t.train_id} value={t.train_id} title={t.train_id}>{names.train(t.train_id)}</option>
            ))}
          </select>
          <button
            title="Zoom out"
            aria-label="Zoom out"
            disabled={zoom <= 1}
            onClick={() => resize(zoom - 0.5)}
          >
            -
          </button>
          <button
            title="Reset zoom and position"
            onClick={() => {
              scale(1);
              select(null);
              track("");
              viewport.current.scrollTo(0, 0);
            }}
          >
            Reset
          </button>
          <button
            title="Zoom in"
            aria-label="Zoom in"
            disabled={zoom >= 3}
            onClick={() => resize(zoom + 0.5)}
          >
            +
          </button>
        </div>
      }
      cl="map"
    >
      <div
        ref={viewport}
        className="viewport"
        tabIndex={0}
        role="region"
        aria-label="Pan with arrow keys, touch or drag"
        onPointerDown={(e) => {
          const b = e.currentTarget;
          drag.current = {
            x: e.clientX,
            y: e.clientY,
            l: b.scrollLeft,
            t: b.scrollTop,
          };
        }}
        onPointerMove={(e) => {
          const b = e.currentTarget,
            d = drag.current;
          if (!d || !e.buttons || e.pointerType === "touch") return;
          if (Math.abs(d.x - e.clientX) + Math.abs(d.y - e.clientY) > 5) {
            d.moved = true;
            b.setPointerCapture(e.pointerId);
            b.scrollTo(d.l + d.x - e.clientX, d.t + d.y - e.clientY);
          }
        }}
        onPointerUp={() => {
          setTimeout(() => (drag.current = null), 0);
        }}
        onPointerCancel={() => (drag.current = null)}
      >
        <svg
          style={{ width: zoom * 100 + "%", minWidth: zoom * 760 }}
          viewBox="0 0 916 280"
          aria-label="Directional blocks and stations, New Delhi to Kanpur"
          role="group"
        >
          {s.arcs.map((a) => {
            if (drawn.has(a.block)) return null;
            drawn.add(a.block);
            const shared = names.bidirectional.has(a.block);
            const [x, y] = coords[a.source],
              [u, v] = coords[a.target],
              r = states[a.block],
              dy = shared ? 0 : a.direction === "UP" ? 7 : -7;
            const route = service?.route.some(id => s.arcs.some(arc => arc.id === id && arc.block === a.block));
            const color =
              focus?.resource === a.block
                ? "#ff9369"
                : train && pos?.resource_id === a.block ? "#ffffff"
                : r.count
                  ? "#e3c287"
                  : !r.available
                    ? "#ef815d"
                    : active === a.block
                      ? "#b4e59a"
                      : "#688373";
            const mx = (x + u) / 2,
              my = (y + v) / 2 + dy;
            if (r.count)
              marks.push(
                <g
                  key={a.id}
                  className="trainMark"
                  tabIndex="0"
                  role="button"
                  aria-label={"Inspect " + names.train(r.occupants[0].train_id)}
                  onClick={() => pick(r)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      pick(r);
                    }
                  }}
                  transform={
                    "translate(" + mx + "," + (my + (dy < 0 ? -56 : 56)) + ")"
                  }
                >
                  <title>{names.train(r.occupants[0].train_id)} · {r.occupants[0].train_id}</title>
                  <rect
                    x="-46"
                    y="-12"
                    width="92"
                    height="24"
                    rx="2"
                    stroke={
                      r.occupants.some((o) => o.train_id === train)
                        ? "white"
                        : "none"
                    }
                    strokeWidth="2"
                    fill={
                      r.occupants.some((o) => hot.has(o.train_id))
                        ? "#ff9369"
                        : "#e3c287"
                    }
                  />
                  <text y="4" fill="#111c18">
                    {names.number(r.occupants[0].train_id)} {shared ? "" : x < u ? "→" : "←"}
                  </text>
                  <path
                    stroke="#e3c287"
                    strokeDasharray="3 3"
                    d={"M0 " + (dy < 0 ? 12 : -12) + "v" + (dy < 0 ? 38 : -38)}
                  />
                </g>,
              );
            return (
              <g
                key={a.id}
                className="rail"
                tabIndex="0"
                role="button"
                aria-label={names.resource(a.block)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    pick(r);
                  }
                }}
                onClick={() => pick(r)}
              >
                {route && <path stroke="#b4e59a" strokeWidth="12" opacity=".45"
                  d={"M" + x + " " + (y+dy) + " L" + u + " " + (v+dy)} />}
                <title>{names.resource(a.block)} · {a.block}</title>
                <path
                  stroke={color}
                  strokeWidth={r.count || focus?.resource === a.block ? 6 : 4}
                  d={"M" + x + " " + (y + dy) + " L" + u + " " + (v + dy)}
                />
                <path
                  stroke="transparent"
                  strokeWidth="12"
                  d={"M" + x + " " + (y + dy) + " L" + u + " " + (v + dy)}
                />
                <text x={mx} y={my + 4} fill="white">
                  {shared ? "↔" : x < u ? "›" : "‹"}
                </text>
              </g>
            );
          })}
          {s.stations.map((t) => {
            const [x, y] = coords[t.id];
            const sr = s.resources.filter((r) => r.station === t.id);
            return (
              <g key={t.id} transform={"translate(" + x + "," + y + ")"}>
                {stationId === t.id && <circle r="19" fill="none" stroke="#b4e59a" strokeWidth="3" strokeDasharray={pos?.resource_id ? undefined : "4 3"}/>}
                <rect
                  x="-7"
                  y="-14"
                  width="14"
                  height="28"
                  rx="7"
                  stroke={
                    sr.some((r) => r.id === active || r.id === focus?.resource) ? "#ff9369" : "#eef2df"
                  }
                  strokeWidth="3"
                  fill={
                    sr.some((r) => states[r.id].count) ? "#ddbf86" : "#1c2923"
                  }
                />
                <text y="-25">{t.id}</text>
                <text y="34" className="place">
                  {names.station(t.id).split(" ").map((word, index) => (
                    <tspan key={index} x="0" dy={index ? 13 : 0}>{word}</tspan>
                  ))}
                </text>
              </g>
            );
          })}
          {marks}
        </svg>
      </div>
      <div className="legend">
        ● Station <b>━ Occupied · numbered marker = moving</b>
        <span>━ Available</span>
        <i>━ Unavailable</i>
        {focus && <strong>━ Selected conflict</strong>}
        <span>Down → &nbsp; Up ←</span>
      </div>
      <StationGroups data={data} inspect={inspectTrain} selected={train} hot={hot} />
      {focus && <div className="focusLine">Conflict participants · {names.explain(focus.train_ids.join(", "))} · {names.place(focus.resource)}</div>}
      <div className="readout" aria-live="polite">
        <strong>
          Snapshot {st.state_version} · {Math.round(100 * zoom)}%
        </strong>
        {resource ? (
          <span>
            {names.place(resource.resource_id)} · {resource.count}/
            {resource.effective_capacity} occupied · {resource.speed_kmh} km/h ·{" "}
            {resource.occupants.map((o) => names.train(o.train_id)).join(", ")}{" "}
            {resource.disruptions.map(names.resource).join(", ")}
          </span>
        ) : (
          <span>
            Select a block or train for details. Drag to pan when zoomed.
          </span>
        )}
        {pos && (
          <span>
            {names.service(pos.train_id)} · {direction(service.direction)} · {label(pos.lifecycle)} · {duration(pos.delay)} delay
            <br />{pos.resource_id ? "Location: "+names.resource(pos.resource_id) :
              pos.lifecycle==="COMPLETED" ? "Finished at "+names.station(service.destination) : "Planned origin: "+names.station(service.origin)+" (no occupancy)"}
            {" · "}Next station: {pos.lifecycle==="NOT_RELEASED" ? names.station(service.origin) :
              names.station(pos.times[pos.stop_index+1]?.station)} · Destination: {names.station(service.destination)}
            <br />Route in pale green · {service.stops.map(stop => names.station(stop.station)).join(" → ")}
          </span>
        )}
      </div>
    </Card>
  );
}
