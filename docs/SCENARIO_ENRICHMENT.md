# Phase 6A coverage gate

derive(source) returns a Derived envelope with source_fingerprint, profile, scenario and trusted policy. Retain the envelope for provenance. Use a separate ID and initialize an independent twin for its scenario. Never relabel historical snapshots. The existing schema 2.0 exchange supports the derived scenario unchanged. The research-1 registry regenerates the expected derivative from configuration and requires equality. Standard preserves Phase 5 assumptions. Explicit tests can inject a registry in Python only.

Each junction resource and ordered incoming/outgoing arc pair uniquely identifies a movement. movement_id hashes this tuple. Synthetic restrictions include shared approaches and opposing traffic. Compatible examples use separate explicit test configurations. The generated profile conservatively excludes simultaneous movements. There is no actual interlocking layout.

## Static audit

Run python -m experiments.enrichment_audit from backend. Seeds 0 through 999 cycle normal, single, compound, congestion (167 each), opposing and maintenance (166 each). All 1,000 reconstructed successfully. Repeated derivation, canonical preservation, unique fingerprints and registry equality passed. See backend/experiments/enrichment_audit.json.

| Missing information | Before | After |
| --- | ---: | ---: |
| Train length | 20000 | 0 |
| Topological movement mappings including traversal duration | 12000 | 0 |
| Junction clearance profiles | 2000 | 0 |
| Stops lacking permitted station tracks on known data | 0 | 0 |
| Stops lacking holding locations | 0 | 0 |
| Missing physical headway | 0 | 0 |

Lengths are scenario data. Mappings and clearance are trusted policy data. Platforms, loops, speeds, class permissions, directions, minimum dwell, block lengths and disruptions already exist. Initial pending trains have no continuing occupancy. Intermediate occupation and clearance require actual scenario-local journal evidence. No event history is synthesized to repair incomplete input. No timetable demand, priority or blocking restriction is removed. Static coverage does not establish operational feasibility. Unit demand, fixed paths and synthetic movement incompatibility remain modelling assumptions.
