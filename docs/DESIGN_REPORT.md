# Phase 16.1 | RailOpt AI visual redesign

[Public project](http://127.0.0.1:8016/) · [Controller](http://127.0.0.1:8016/#/controller) · [Operational API matrix](CONSOLE_API.md)

## Design system

The public page uses an original rail-switch monogram, an editorial serif accent, a freight photograph and a five-step architecture diagram. A guest can inspect the project, experiment findings and limitations without contacting protected endpoints. Vite reads only selected aggregate metrics from existing Phase 12, 13 and 14 JSON at build time. The authenticated console continues to request live data through the gateway.

| Token | Value | Role |
|---|---|---|
| Deep Forest | #111C18 | Navigation, schematic and primary text |
| Carbon Green | #1C2923 | Layered dark surfaces |
| Warm Ivory | #F6F3EA | Reading surface |
| Brushed Brass | #C5A36A | Wordmark, rules and interaction accents |
| Railway Green | #406B55 | Primary controls and quantitative bars |
| Burnt Copper | #B8633C | Attention, timeline and focus |

[Base tokens](../frontend/src/design/base.css) define color, contrast variants, spacing, typography, borders, shadows and interaction timing. [Public styles](../frontend/src/design/home.css) and [console styles](../frontend/src/console.css) implement the two contexts. Inter is a locally preloaded Latin variable WOFF2 with [SIL OFL 1.1](../frontend/src/design/Inter-LICENSE.txt). Georgia and system monospace provide editorial emphasis and technical labels. The [freight photograph](https://images.unsplash.com/photo-1474487548417-781cb71495f3) is used under the [Unsplash License](https://unsplash.com/license). The two local WebP variants are 107,512 and 376,508 bytes. The photograph illustrates the subject and is unrelated to the synthetic corridor evidence.

The landing entrance uses staggered CSS keyframes, native section links, IntersectionObserver and a progressive CSS scroll timeline for subtle image movement. User scrolling stays native. Operational view changes use a 140 ms transition. Bar charts animate scale, and controls provide focus and press feedback. Reduced-motion preferences disable animations, transitions and smooth scrolling.

## Controller changes

The [route entry](../frontend/src/Routes.jsx) splits the public homepage, console and legacy viewer. The [shell](../frontend/src/Console.jsx) owns session, snapshot checks, status, sidebar and responsive navigation. [Page modules](../frontend/src/desk) share tables, panels, time formatting and API errors. The schematic supports 100-300% zoom, scroll, drag, reset, keyboard inspection, train selection, occupancy, restrictions and conflict focus. Selecting a train centers its current or next resource when available. A single comparison table places validated objectives, coverage indicators, throughput and solver status side by side. The timeline uses one common time scale for the displayed windows. Audit filtering explicitly applies to the current page only.

Decisions still require a controller-owned presentation, a fresh snapshot and independent backend evaluation. Modified schedules require an explanation. Receipts appear only after persistence. The original synthetic-only boundary, current authentication scheme, API contracts, scientific algorithms and controller review restrictions remain unchanged.

## Final verification

| Check | Outcome |
|---|---|
| Python regression | 606 passed, 0 failed or skipped in 157.48 s. Existing Starlette TestClient and PyTorch Geometric deprecations |
| Oxlint | 0 errors, 40 inherited warnings |
| Production build | Passed in 979 ms. Initial JS 229.05 kB (72.28 kB gzip), console chunk 16.57 kB (6.25 kB gzip). Previous single JS bundle 544.45 kB. The reduction applies to initial loading only |
| Preservation | Database, WAL, SHM, dependency manifest and lockfile match their backup. All 2,271 prior experiment checksums matched |
| Browser | Chrome desktop 1500 x 1100, tablet 850 x 1100 and mobile 390 x 844. Actual rendered screenshots below |
| Browser workflow | Public architecture selection, failed login, registration, protected launch and reauthentication, sidebar, schematic zoom/pan/reset, train selection, mobile navigation, conflict details, validation, acceptance, invalid and successful modifications, simulation, ETA, maintenance review, replay, both downloaded exports, analytics, offline recovery and reduced motion |

Browser review exposed a corrupted separator, mobile sidebar overflow and a missing hybrid throughput field. The final interface normalizes throughput_per_hour and throughput from the two contracts. Browser checks include a numeric throughput assertion and page overflow checks. No optimistic success is used.

### Lighthouse 13.9.1

[Measured results](screens161/lighthouse.json). Desktop preset in local headless Chrome, simulated throttling, storage reset disabled to preserve authentication, one recorded final navigation per page. Each authenticated page was checked for its actual rendered content. Measurements describe this local run and can vary. They are not field data, a security audit or accessibility certification.

| Route | Performance | Accessibility | Best practices | SEO | FCP ms | LCP ms | TBT ms | CLS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Homepage |99|100|100|100|213|830|0|0|
| Dashboard |98|100|100|100|298|919|100|0.0131|
| Analytics |100|100|100|100|210|341|0|0.0131|

### Reproduce

Start the server from the repository root. Use a second PowerShell window for verification. Browser tests create local demo accounts and persistent synthetic audit events. Chrome can be selected with CHROME_PATH. Lighthouse tooling resides under the ignored development directory. Its scripts save only aggregate performance data.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-RailOpt.ps1
```

```powershell
Set-Location backend
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
Set-Location ../frontend
npm.cmd run lint
npm.cmd run build
npm.cmd install --prefix ../.console16 --ignore-scripts --no-audit --no-fund lighthouse@13.9.1
node audit161.mjs
node e2e16.mjs
```

Only Chromium viewports were exercised. The dashboard polls the current twin every ten seconds. Simulated time advances through synthetic events. The schematic is corridor-specific and scrolls within its panel on small screens. Maintenance supports one mandatory full closure per submission in this UI. Advanced overrides use structured JSON. No physical railway activity can be authorized here. Phase 17 has not started.

## Browser captures


### Public homepage

![Public homepage](screens161/00-home.png)

### Controller dashboard

![Controller dashboard](screens161/01-dashboard.png)

### Conflict intelligence

![Conflict intelligence](screens161/02-conflicts.png)

### Recommendation comparison

![Recommendation comparison](screens161/03-recommendations.png)

### Simulation laboratory

![Simulation laboratory](screens161/04-simulation.png)

### ETA and AI research

![ETA and AI research](screens161/05-predictions.png)

### Maintenance timeline

![Maintenance timeline](screens161/06-maintenance.png)

### Audit history

![Audit history](screens161/07-audit.png)

### Measured analytics

![Measured analytics](screens161/08-analytics.png)

### Tablet console

![Tablet console](screens161/09-tablet.png)

### Mobile homepage

![Mobile homepage](screens161/10-mobile-home.png)

### Tablet homepage

![Tablet homepage](screens161/11-tablet-home.png)

### Sign in

![Sign in](screens161/12-login.png)

### Mobile console

![Mobile console](screens161/13-mobile-console.png)

### Registration

![Registration](screens161/14-register.png)

### Mobile conflict review

![Mobile conflict review](screens161/15-mobile-conflicts.png)
