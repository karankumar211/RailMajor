import { scenarioTitle, duration } from "./desk/presentation.mjs";
import { useState, useEffect, useCallback, useRef } from "react";
import {
  LayoutDashboard,
  GitFork,
  Layers,
  FlaskConical,
  BrainCircuit,
  Wrench,
  History,
  ChartColumn,
  LogOut,
  RefreshCw,
  ArrowRight,
  PanelLeft,
  Clock3,
  Radio,
} from "lucide-react";
import "./console.css";
import { lazy, Suspense } from "react";
import Brand from "./design/Brand";
import { api, uid, clock, tag } from "./desk/shared";
import { Card } from "./desk/panels";
import Params from "./desk/Block";
import Login from "./desk/Login";
const paths = [
  "overview",
  "conflicts",
  "recommendations",
  "simulation",
  "prediction",
  "maintenance",
  "audit",
  "analytics",
];
function current() {
  return Math.max(0, paths.indexOf(location.hash.split("/")[2]));
}
const Overview = lazy(() => import("./desk/Overview"));
const Conflicts = lazy(() => import("./desk/Conflicts"));
const Options = lazy(() => import("./desk/Options"));
const Lab = lazy(() => import("./desk/Lab"));
const Research = lazy(() => import("./desk/Research"));
const Archive = lazy(() => import("./desk/Archive"));

const pages = [
  "Overview",
  "Conflicts",
  "Recommendations",
  "Simulation lab",
  "AI research",
  "Maintenance",
  "Audit history",
  "Analytics",
];
const icons = [
  LayoutDashboard,
  GitFork,
  Layers,
  FlaskConical,
  BrainCircuit,
  Wrench,
  History,
  ChartColumn,
];
const titles = [
  "Controller dashboard",
  "Conflict intelligence",
  "AI recommendations",
  "Simulation laboratory",
  "Predictions & AI research",
  "Maintenance planner",
  "Decision history",
  "Research analytics",
];
function Workspace({ logout }) {
  const [revision, bump] = useState(0),
    [page, go] = useState(current),
    [collapsed, fold] = useState(false),
    [catalog, store] = useState(null),
    [key, choose] = useState(""),
    [data, show] = useState(null),
    [busy, wait] = useState(""),
    [error, fail] = useState(""),
    [online, connect] = useState(null),
    [answers, save] = useState({});
  const main = useRef(null);
  const running = useRef(false);
  const [receipts, remember] = useState({});
  const [auditTarget, target] = useState(null);
  const requestKeys = useRef(new Map());
  useEffect(() => {
    const back = () => {
      go(current());
      fail("");
      main.current?.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", back);
    return () => window.removeEventListener("hashchange", back);
  }, []);
  useEffect(() => {
    document.title = titles[page] + " · RailOpt AI";
  }, [page]);
  const run = useCallback(async (title, task) => {
    if (running.current) return;
    running.current = true;
    wait(title);
    fail("");
    try {
      await task();
    } catch (e) {
      fail(e.message);
      main.current?.scrollTo(0, 0);
    } finally {
      running.current = false;
      wait("");
    }
  }, []);
  const refresh = useCallback(async (id) => {
    const d = await api("console/" + id);
    show(d);
    connect(true);
  }, []);
  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const c = await api("console/catalog");
        if (active) {
          store(c);
          choose(c.scenarios[0].id);
          await refresh(c.scenarios[0].id);
        }
      } catch (e) {
        if (active) {
          fail(e.message);
          connect(false);
        }
      }
    }
    init();
    return () => {
      active = false;
    };
  }, [refresh]);
  useEffect(() => {
    if (!key) return;
    let live = true;
    const t = setInterval(async () => {
      try {
        const r = await api("scenarios/" + key + "/twin/state");
        if (live) {
          connect(true);
          if (
            r.state_version &&
            r.snapshot_fingerprint !== data?.snapshot &&
            r.scenario_id === key
          )
            await refresh(key);
        }
      } catch {
        if (live) connect(false);
      }
    }, 10000);
    return () => {
      live = false;
      clearInterval(t);
    };
  }, [key, data, refresh]);
  const change = (i) => {
    if (i !== 6) target(null);
    window.location.assign("#/controller/" + paths[i]);
    go(i);
    fail("");
    main.current?.scrollTo(0, 0);
  };
  const scope = {
    version: data?.state.state_version,
    snapshot: data?.snapshot,
  };
  const work = page === 5;
  const answer = answers[key + scope.snapshot + work];
  function generate(v) {
    run(
      work
        ? "Finding maintenance windows"
        : "Generating and validating schedules",
      async () => {
        const body = work
          ? {
              program: {
                version: "maintenance-1",
                requests: [
                  {
                    id: "renew",
                    mode: "closure",
                    resource: v.block,
                    earliest: v.start,
                    latest: v.latest,
                    duration: v.duration,
                    priority: v.priority,
                  },
                ],
              },
            }
          : { learned: true };
        save((o) => ({ ...o, [key + scope.snapshot + work]: null }));
        const r = await api(
          "audit/scenarios/" + key + "/display",
          { ...scope, ...body },
          uid(),
        );
        save((o) => ({ ...o, [key + scope.snapshot + work]: work ? {...r, form:v} : r }));
        if (!work) change(2);
      },
    );
  }
  return (
    <>
      <nav aria-label="Compact navigation" className="compact" inert={!!busy}>
        <Brand />
        <select
          aria-label="Workspace page"
          value={page}
          onChange={(e) => change(Number(e.target.value))}
        >
          {pages.map((p, i) => (
            <option value={i} key={p}>
              {p}
            </option>
          ))}
        </select>
        <button title="Sign out" aria-label="Sign out" onClick={logout}>
          <LogOut />
        </button>
      </nav>
      <aside
        className={collapsed ? "folded" : ""}
        inert={!!busy}
        aria-label="Controller navigation"
      >
        <button
          className="fold"
          title="Toggle sidebar"
          aria-label="Toggle sidebar"
          aria-expanded={!collapsed}
          onClick={() => fold(!collapsed)}
        >
          <PanelLeft />
        </button>
        <Brand />
        <small>OPERATIONS</small>
        {pages.map((n, i) => {
          const Icon = icons[i];
          return (
            <div key={n}>
              {i === 3 && <small>PLANNING</small>}
              {i === 6 && <small>RECORDS</small>}
              <button
                title={n}
                aria-label={n}
                aria-current={page === i ? "page" : undefined}
                onClick={() => change(i)}
              >
                <Icon size={18} />
                <span>{n}</span>
              </button>
            </div>
          );
        })}
        <footer>
          <Radio size={17} /> Synthetic only<p>Advisory workspace</p>
        </footer>
        <button title="Sign out" aria-label="Sign out" onClick={logout}>
          <LogOut size={18} />
          <span>Sign out</span>
        </button>
      </aside>
      <main ref={main} inert={!!busy}>
        <header>
          <span className="mode">Synthetic · Advisory only</span>
          <span>
            <Radio size={16} />
            {online === false
              ? "Disconnected"
              : online
                ? "Connected"
                : "Connecting"}
          </span>
          <span>
            <Clock3 size={16} /> Simulation {clock(data?.state.simulation_time)}
          </span>
          <span>{catalog?.username}</span>
        </header>
        <article>
          <div className="bar heading">
            <div>
              <small>
                RAILOPT &nbsp; / &nbsp;{" "}
                {page >= 6 ? "RECORDS" : "SYNTHETIC WORKSPACE"}
              </small>
              <h1>{titles[page]}</h1>
            </div>
            <div className="tools">
              {catalog && (
                <select
                  aria-label="Scenario"
                  value={key}
                  onChange={(e) => {
                    const id = e.target.value;
                    run("Loading digital twin", async () => {
                      await refresh(id);
                      choose(id);
                    });
                  }}
                >
                  {catalog.scenarios.map((x) => (
                    <option key={x.id} value={x.id}>
                      {scenarioTitle(x)}
                    </option>
                  ))}
                </select>
              )}
              <button
                className="outline"
                aria-label="Refresh snapshot"
                onClick={() =>
                  key
                    ? run("Refreshing twin", async () => {
                        await refresh(key);
                        bump((n) => n + 1);
                      })
                    : location.reload()
                }
              >
                <RefreshCw size={16} />
              </button>
            </div>
          </div>
          {data && page < 6 && <div className="scenarioNote">
            <span>{catalog?.scenarios.find(x=>x.id===key)?.rolling ?
              "Replayed snapshot · time is paused. Only recorded movements are shown" :
              "Synthetic starting snapshot · "+scenarioTitle(data.scenario.config)}{" · "}
              {data.scenario.trains.length} trains · {duration(data.scenario.config.horizon)} horizon · {data.scenario.disruptions.length} configured disruptions</span>
            <details><summary>Scenario details</summary>
              {key} · Seed {data.scenario.config.seed} · Scheduled spacing {duration(data.scenario.config.spacing)} · Headway {duration(data.scenario.config.headway)}
            </details>
          </div>}
          {error && <p role="alert">{error}</p>}
          {online === false && (
            <p role="alert">
              Gateway unavailable. Displayed data may be stale.
            </p>
          )}
          {!data && !error && <p role="status">Loading digital twin...</p>}
          <Suspense fallback={<p role="status">Loading view...</p>}>
            {data && (
              <div
                className="content"
                key={key + scope.snapshot + page + "-" + revision}
              >
                {page === 0 && (
                  <Overview
                    data={data}
                    answer={answer}
                    generate={generate}
                    go={change}
                  />
                )}
                {page === 1 && <Conflicts data={data} />}
                {(page === 2 || work) && (
                  <>
                    <Card
                      title={
                        work
                          ? "Mandatory block closure"
                          : "Full-scope comparison"
                      }
                      action={tag("ADVISORY ONLY")}
                    >
                      {work ? (
                        <Params data={data} work submit={generate} initial={answer?.form}
                          onEdit={()=>{if(answer) save(o=>({...o,[key+scope.snapshot+work]:null}));}} />
                      ) : (
                        <>
                          <p>
                            Compare earliest due date, the five dispatch rules and constraint optimization
                            with optional research hints. Only independently
                            validated schedules qualify.
                          </p>
                          <button onClick={generate}>
                            Generate options <ArrowRight />
                          </button>
                        </>
                      )}
                    </Card>
                    <Options
                      scenario={data.scenario}
                      key={answer?.sequence}
                      answer={answer}
                      work={work}
                      run={run}
                      clearError={()=>fail("")}
                      now={data.state.simulation_time}
                      receipt={receipts[answer?.sequence]}
                      viewAudit={sequence => {target(sequence);change(6);}}
                      record={async q => {
                        const body = JSON.stringify(q);
                        const token = requestKeys.current.get(body) ?? uid();
                        requestKeys.current.set(body,token);
                        const r = await api("audit/decisions", q, token);
                        if (r.kind !== q.action || r.selected !== q.selected || !r.sequence)
                          throw Error("Decision not confirmed. Check Audit history.");
                        const keep = event => remember(prev=>({...prev,[q.display]:event}));
                        keep(r);
                        try {
                          const log = await api("audit/history?limit=1&after="+(r.sequence-1));
                          if (log.events[0]?.current === r.current) keep({...r,timestamp:log.events[0].timestamp});
                        } catch { /* The decision was confirmed. History remains independently accessible. */ }
                      }}
                    />
                  </>
                )}
                {page === 3 && <Lab data={data} scope={scope} run={run} />}
                {(page === 4 || page === 7) && (
                  <Research
                    data={data}
                    scope={scope}
                    run={run}
                    analytics={page === 7}
                  />
                )}
                {page === 6 && <Archive run={run} target={auditTarget} />}
              </div>
            )}
          </Suspense>
        </article>
      </main>
      {busy && (
        <div className="busy" role="status">
          <span>{busy}…</span>
        </div>
      )}
    </>
  );
}

export default function Console() {
  const [auth, ready] = useState(!!sessionStorage.getItem("rail16"));
  useEffect(() => {
    const end = () => {
      ready(false);
      document.title = "Sign in · RailOpt AI";
    };
    window.addEventListener("expired", end);
    return () => window.removeEventListener("expired", end);
  }, []);
  return (
    <div className="r16">
      {auth ? (
        <Workspace
          logout={() => {
            sessionStorage.removeItem("rail16");
            ready(false);
          }}
        />
      ) : (
        <Login ready={ready} />
      )}
    </div>
  );
}
