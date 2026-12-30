/* global __EVIDENCE__ */
import { useState, useEffect } from "react";
import Brand from "./design/Brand";
import large from "./design/freight-1920.webp";
import small from "./design/freight-840.webp";
import "./design/home.css";

const stages = [
  [
    "Digital twin",
    "Rebuild the corridor",
    "The twin reconstructs train positions, direction, occupancy and closures from an ordered event journal. Every proposal starts from one identified snapshot.",
  ],
  [
    "Conflict detection",
    "Find competing movements",
    "The detector projects block occupation, spacing and platform demand. Select a finding to trace it back to the trains and time intervals involved.",
  ],
  [
    "Scheduling",
    "Compare feasible paths",
    "Five dispatch policies and a CP-SAT optimizer propose schedules. Learned models can suggest precedence, but a suggestion carries no authority.",
  ],
  [
    "Validation",
    "Check every movement",
    "An independent validator checks the complete train roster and constraints, then recalculates delay. An invalid, incomplete or stale option cannot be accepted.",
  ],
  [
    "Human review",
    "Keep the reasoning",
    "A controller can reject, accept or modify a schedule with an explanation. The audit stores the evidence and allows replay, without sending instructions to trains.",
  ],
];
const results = __EVIDENCE__;
function Launch() {
  return (
    <a className="launch" href="#/controller">
      Launch Controller <span aria-hidden="true">↗</span>
    </a>
  );
}
export default function Home() {
  const [step, set] = useState(0);
  useEffect(() => {
    document.title = "RailOpt AI — Railway traffic decision support";
    if (location.hash)
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
    const observer = new IntersectionObserver((entries) =>
      entries.forEach((e) => {
        if (e.isIntersecting) e.target.classList.add("seen");
      }),
    );
    document.querySelectorAll(".story").forEach((x) => observer.observe(x));
    return () => observer.disconnect();
  }, []);
  return (
    <div className="public" id="top">
      <a className="skip" href="#overview">
        Skip to overview
      </a>
      <header>
        <Brand />
        <nav aria-label="Project">
          <a href="#overview">Overview</a>
          <a href="#system">System</a>
          <a href="#research">Research</a>
        </nav>
        <Launch />
      </header>
      <main>
        <section className="hero">
          <img
            className="film"
            fetchPriority="high"
            src={large}
            srcSet={small + " 840w, " + large + " 1920w"}
            sizes="100vw"
            alt="Freight locomotive pulling a line of tank wagons through open countryside"
          />
          <div className="lead">
            <small>Railway engineering &nbsp; / &nbsp; Research project</small>
            <h1>
              Plan railway traffic.
              <br />
              <em>See the trade-offs.</em>
            </h1>
            <p>
              Explore conflicts, compare train schedules and test maintenance
              windows in a synthetic railway digital twin.
            </p>
            <div>
              <Launch />
              <a href="#system">Explore the system &nbsp; ↓</a>
            </div>
          </div>
          <div className="caption">
            <span>01 &nbsp; / &nbsp; Synthetic corridor study</span>
            <span>Decision support only</span>
          </div>
        </section>
        <section className="story" id="overview">
          <small>01 &nbsp; / &nbsp; The scheduling problem</small>
          <div className="pair">
            <h2>
              Two trains.
              <br />
              <em>One clear block.</em>
            </h2>
            <div>
              <p>
                When two services need the same track, choosing which goes first
                can shift delays across the corridor. A platform change or a
                maintenance closure can change the answer again.
              </p>
              <p>
                RailOpt AI lets a controller inspect these choices before
                recording a decision. A simulation lab compares dispatch
                policies under the same disruption. Arrival forecasts show
                uncertainty at each recorded block entry.
              </p>
            </div>
          </div>
        </section>
        <section className="story dark" id="system">
          <small>02 &nbsp; / &nbsp; System architecture</small>
          <h2>From observation to decision</h2>
          <div className="line">
            {stages.map(([title], i) => (
              <button
                key={title}
                aria-pressed={step === i}
                aria-controls="stage"
                onClick={() => set(i)}
              >
                <span>0{i + 1}</span>
                {title}
              </button>
            ))}
          </div>
          <div id="stage" className="pair" aria-live="polite">
            <h3>{stages[step][1]}</h3>
            <p key={step}>{stages[step][2]}</p>
          </div>
        </section>
        <section className="story" id="research">
          <small>03 &nbsp; / &nbsp; Measured results</small>
          <h2>What the experiments found</h2>
          <div className="finding">
            <strong>{results.hybrid}%</strong>
            <p>
              Lower mean weighted delay for hybrid selection compared with
              earliest due date (EDD) across {results.n} matched synthetic
              scenarios.
            </p>
          </div>
          <div className="finding">
            <strong>{results.maintenance}%</strong>
            <p>
              Lower mean weighted delay for bounded maintenance search versus
              low-demand windows. It retained {results.jobs} mandatory jobs over{" "}
              {results.cases} scenarios and used more computation.
            </p>
          </div>
          <div className="finding">
            <strong>{results.illegal}</strong>
            <p>
              Illegal action selections by masked PPO in its test set. It still
              incurred more delay than EDD. Strong graph classification accuracy
              also failed to produce better schedules.
            </p>
          </div>
        </section>
        <section className="story limits">
          <small>04 &nbsp; / &nbsp; Scope and accountability</small>
          <div className="pair">
            <h2>
              Human judgment
              <br />
              <em>stays in control.</em>
            </h2>
            <div>
              <p>
                Each option includes its source, affected trains, objective and
                independent validation evidence. An advisory decision can be
                replayed against its original snapshot.
              </p>
              <p>
                These studies use synthetic data and bounded solver budgets.
                They establish neither global optimality nor real-world safety.
                RailOpt AI cannot control signals, trains, interlocking or
                maintenance work.
              </p>
              <Launch />
            </div>
          </div>
        </section>
      </main>
      <footer>
        <Brand />
        <a href="https://images.unsplash.com/photo-1474487548417-781cb71495f3">
          Railway photograph · Unsplash
        </a>
        <a href="#top">Back to top ↑</a>
      </footer>
    </div>
  );
}
