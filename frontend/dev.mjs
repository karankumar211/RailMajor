import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";

async function startConsole() {
  // The standalone app on 8000 lacks the integrated console endpoints.
  const backend = spawn(
    ".\\.venv312\\Scripts\\python.exe",
    ["-E", "-u", "-m", "console16.start", "--presentation", "--no-browser"],
    { cwd: new URL("../backend/", import.meta.url), stdio: "inherit" },
  );
  let failure;
  backend.on("error", error => { failure = error.message; });
  backend.on("exit", code => {
    if (code !== 0) {
      failure = "RailOpt backend stopped. Check the startup messages above.";
      console.error(failure);
    }
  });
  for (let attempt = 0; attempt < 120; attempt++) {
    if (failure) throw new Error(failure);
    // A clean exit means the launcher verified an existing server.
    if (backend.exitCode === 0) return;
    try {
      const res = await fetch("http://127.0.0.1:8016/api/v1/console/catalog", {
        signal: AbortSignal.timeout(1500),
      });
      await res.body?.cancel();
      if (res.status === 401) return;
    } catch {
      // The listener opens after initialization.
    }
    await delay(1000);
  }
  throw new Error("RailOpt did not become ready on 8016. Check Start RailOpt.cmd.");
}

if (process.platform === "win32") await startConsole();
await import("./node_modules/vite/bin/vite.js");
