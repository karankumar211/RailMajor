// Real Chromium CDP pipe, local SQLite research service. No stored password.
import { spawn } from "node:child_process";
import {
  mkdtempSync,
  readFileSync,
  existsSync,
  writeFileSync,
  mkdirSync,
  rmSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
const profile = mkdtempSync(join(tmpdir(), "rail16-"));
const chrome = spawn(
  process.env.CHROME_PATH ||
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
  [
    "--headless=new",
    "--remote-debugging-pipe",
    "--no-first-run",
    "--disable-background-networking",
    "--disable-gpu",
    "--user-data-dir=" + profile,
    "about:blank",
  ],
  { windowsHide: true, stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] },
);
const pending = new Map();
let buffer = "",
  seq = 0,
  sid;
chrome.stdio[4].setEncoding("utf8");
chrome.stdio[4].on("data", (chunk) => {
  buffer += chunk;
  let i;
  while ((i = buffer.indexOf("\0")) >= 0) {
    const m = JSON.parse(buffer.slice(0, i));
    buffer = buffer.slice(i + 1);
    if (m.id) {
      pending.get(m.id)?.(m);
      pending.delete(m.id);
    }
    if (m.method === "Runtime.exceptionThrown")
      console.error(
        m.params.exceptionDetails.exception?.description?.slice(0, 250),
      );
  }
});
function call(method, params = {}, sessionId = sid) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, (m) =>
      m.error ? reject(Error(m.error.message)) : resolve(m.result),
    );
    chrome.stdio[3].write(
      JSON.stringify({ id, method, params, sessionId }) + "\0",
    );
  });
}
const sleep = (t) => new Promise((r) => setTimeout(r, t));
async function js(expression) {
  const r = await call("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (r.exceptionDetails) throw Error(r.exceptionDetails.exception.description);
  return r.result.value;
}
const has = (t) =>
  '(document.body?.innerText||"").toLowerCase().includes(' +
  JSON.stringify(t.toLowerCase()) +
  ")";
async function wait(expression) {
  for (let n = 0; n < 300; n++) {
    if (await js(expression)) return;
    await sleep(250);
  }
  throw Error("Missing " + expression);
}
async function button(name) {
  const target =
    '[...document.querySelectorAll("button")].find(b=>b.textContent.trim()===' +
    JSON.stringify(name) +
    "&&!b.disabled)";
  await wait("!!" + target + '&&!document.querySelector(".busy")');
  await js(target + ".click()");
  await sleep(200);
}
async function fill(selector, value) {
  await js(
    "(()=>{let i=document.querySelector(" +
      JSON.stringify(selector) +
      ');Object.getOwnPropertyDescriptor(Object.getPrototypeOf(i),"value").set.call(i,' +
      JSON.stringify(value) +
      ');i.dispatchEvent(new Event("input",{bubbles:true}));i.dispatchEvent(new Event("change",{bubbles:true}))})()',
  );
}
const size = (width, height) =>
  call("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: 1,
    mobile: false,
  });
const finalStudy = process.argv.includes("--phase17");
const screens = process.env.RAILOPT_RELEASE_CHECK === "1"
  ? "../docs/screens18"
  : finalStudy ? "../docs/screens17" : "../docs/screens161";
async function shot(name, expected) {
  await wait(has(expected) + '&&!document.querySelector(".busy")');
  await sleep(name === "00-home" ? 1100 : 420);
  if (
    await js(
      "document.documentElement.scrollWidth>innerWidth||!![...document.querySelectorAll('.r16 main')].find(x=>x.scrollWidth>x.clientWidth+1)",
    )
  )
    throw Error("Page overflow at " + name);
  const { data } = await call("Page.captureScreenshot", { format: "png" });
  writeFileSync(
    screens + "/" + name + ".png",
    Buffer.from(data, "base64"),
  );
  console.log("PASS", name);
}
try {
  const { targetId } = await call("Target.createTarget", {
    url: "about:blank",
  });
  sid = (await call("Target.attachToTarget", { targetId, flatten: true }))
    .sessionId;
  await call("Runtime.enable");
  await call("Page.enable");
  await call("Network.enable");
  await size(1500, 1100);
  await call("Browser.setDownloadBehavior", {
    behavior: "allow",
    downloadPath: profile,
  });
  mkdirSync(screens, { recursive: true });
  await call("Page.navigate", { url: "http://127.0.0.1:8016/" });
  await wait(has("Plan railway traffic"));
  await js("document.querySelector('.hero img').decode()");
  await shot("00-home", "Launch Controller");
  await size(390, 844);
  await shot("10-mobile-home", "Launch Controller");
  await size(850, 1100);
  await shot("11-tablet-home", "Launch Controller");
  await size(1500, 1100);
  await js("document.querySelectorAll('.line button')[3].click()");
  await wait(has("Check every movement"));
  await js("document.querySelector('.hero .launch').click()");
  await shot("12-login", "Sign in to your console");
  const name = "demo_" + randomUUID().slice(0, 6),
    pw = randomUUID();
  await fill("[name=username]", name);
  await fill("[name=password]", pw);
  await button("Sign in");
  await wait('!!document.querySelector("[role=alert]")');
  await button("Create controller account");
  await shot("14-register", "Create local account");
  await button("Register");
  await wait(has("Train register"));
  await js("document.querySelector('.fold').click()");
  await wait("!!document.querySelector('aside.folded')");
  await js("document.querySelector('.fold').click()");
  await js("document.querySelector('[title=\"Zoom in\"]').click()");
  await wait(has("150%"));
  await js("document.querySelector('.viewport').scrollTo(160,0)");
  await wait("document.querySelector('.viewport').scrollLeft>0");
  await button("Reset");
  await fill(".mapTools select", "TR_12423");
  await wait(has("TR_12423"));
  await size(390, 844);
  await shot("13-mobile-console", "Train register");
  await fill(".compact select", "1");
  await wait(has("Conflict evidence"));
  await shot("15-mobile-conflicts", "Conflict evidence");
  await size(1500, 1100);
  await button("Conflicts");
  await shot("02-conflicts", "Conflict evidence");
  await button("Recommendations");
  await button("Generate options");
  await shot("03-recommendations", "Accept");
  await wait(
    "Number(document.querySelector('tbody tr td:nth-child(5)').textContent)>0",
  );
  await button("Accept");
  await wait(has("accepted"));
  await button("Modify");
  await wait('!!document.querySelector("textarea")');
  await fill("textarea", "{}");
  await fill("label input", "Invalid test override");
  await button("Validate & record");
  await wait('!!document.querySelector("[role=alert]")');
  await button("Load option 2");
  await button("Validate & record");
  await wait(has("modified"));
  await button("Overview");
  await shot("01-dashboard", "Review 3 options");
  await size(850, 1100);
  await shot("09-tablet", "Train register");
  await size(1500, 1100);
  await button("Simulation lab");
  await button("Compare policies");
  await shot("04-simulation", "Event playback");
  await button("AI research");
  await shot("05-predictions", "runtime-eta");
  await button("Maintenance");
  await button("Plan closure");
  await shot("06-maintenance", "Record review");
  await button("Record review");
  await wait(has("maintenance reviewed"));
  await button("Audit history");
  await shot("07-audit", "Chain verified");
  await button("Replay");
  await wait(has("Reconstructed twin"));
  for (const fmt of ["JSON", "CSV"]) {
    await button("Export " + fmt);
    const path = join(profile, "railopt-audit." + fmt.toLowerCase());
    for (let i = 0; i < 100 && !existsSync(path); i++) await sleep(150);
    const content = readFileSync(path, "utf8");
    if (
      !content.includes("maintenance_reviewed") ||
      !content.includes("accepted")
    )
      throw Error("Missing export evidence");
    console.log("PASS verified " + fmt + " download");
  }
  await button("Analytics");
  await shot("08-analytics", "CP-SAT");
  if (finalStudy) {
    await wait(has("600 matched snapshots"));
    await button("Realized completion");
    await shot("08-realized", "Hidden fixed");
  }
  await button("Masked PPO");
  await wait(has("test_summary"));
  await call("Network.emulateNetworkConditions", {
    offline: true,
    latency: 0,
    downloadThroughput: -1,
    uploadThroughput: -1,
  });
  await wait(has("Disconnected"));
  console.log("PASS offline detection");
  await call("Network.emulateNetworkConditions", {
    offline: false,
    latency: 0,
    downloadThroughput: -1,
    uploadThroughput: -1,
  });
  await wait("!" + has("Disconnected"));
  await js("document.querySelector('aside .brand').click()");
  await wait(has("Plan railway traffic"));
  await js("document.querySelector('.launch').click()");
  await wait(has("Train register"));
  await call("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-reduced-motion", value: "reduce" }],
  });
  if (
    !(await js(
      "getComputedStyle(document.querySelector('.content')).animationName==='none'",
    ))
  )
    throw Error("Reduced motion not honored");
  await button("Sign out");
  await fill("[name=username]", name);
  await fill("[name=password]", pw);
  await button("Sign in");
  await wait(has("Train register"));
  console.log("PASS reauthentication");
} catch (e) {
  console.log(
    e.message,
    await js("document.body.innerText.slice(0,750)").catch(() => ""),
  );
  process.exitCode = 1;
} finally {
  const exit = once(chrome, "exit");
  chrome.stdio[3].write(
    JSON.stringify({ id: ++seq, method: "Browser.close" }) + "\0",
  );
  await exit;
  rmSync(profile, {
    recursive: true,
    force: true,
    maxRetries: 4,
    retryDelay: 250,
  });
}
