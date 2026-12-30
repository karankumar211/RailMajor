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
    wait(title);
    fail("");
    try {
      await task();
    } catch (e) {
      fail(e.message);
      main.current?.scrollTo(0, 0);
    } finally {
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
        save((o) => ({ ...o, [key + scope.snapshot + work]: r }));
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
            <Clock3 size={16} /> SIM {clock(data?.state.simulation_time)}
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
                      {x.rolling ? "Rolling traffic" : x.family} ·{" "}
                      {x.id.slice(6)}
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
                        <Params data={data} work submit={generate} />
                      ) : (
                        <>
                          <p>
                            Compare EDD, the conventional portfolio and CP-SAT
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
                      key={answer?.sequence}
                      answer={answer}
                      work={work}
                      run={run}
                      record={(q) => api("audit/decisions", q, uid())}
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
                {page === 6 && <Archive run={run} />}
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
