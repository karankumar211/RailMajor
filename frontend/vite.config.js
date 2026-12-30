import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { readFileSync } from "node:fs";

function study(phase, name = "summary") {
  return JSON.parse(
    readFileSync(
      new URL(
        "../backend/experiments/phase" + phase + "/" + name + ".json",
        import.meta.url,
      ),
    ),
  );
}
const hybrid = study(13).methods,
  maintenance = study(14),
  ppo = study(12, "test_summary").methods;
const gain = (baseline, trial) =>
  (100 * (1 - trial.weighted / baseline.weighted)).toFixed(2);
export default defineConfig({
  define: {
    __EVIDENCE__: JSON.stringify({
      hybrid: gain(hybrid.EDD, hybrid.Hybrid),
      n: hybrid.Hybrid.n,
      maintenance: gain(maintenance.low, maintenance.optimized),
      jobs: maintenance.optimized.fulfilled,
      cases: maintenance.optimized.n,
      illegal: ppo.PPO.illegal,
    }),
  },
  server: { proxy: { "/api": "http://127.0.0.1:8016" } },
  plugins: [react()],
});
