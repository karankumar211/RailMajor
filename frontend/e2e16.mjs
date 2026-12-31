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
  throw Error("Missing " + expression + " " + await js("document.querySelector('[role=alert]')?.innerText||''"));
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
  await wait("!!document.querySelector(" + JSON.stringify(selector) + ")");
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
const qa = process.argv.includes("--qa");
async function cycle(selector) {
  const key = JSON.stringify(selector);
  await wait("!!document.querySelector("+key+")");
  const values = await js("Array.from(document.querySelector("+key+").options,o=>o.value)");
  for (const v of [...values.slice(1),values[0]]) {
    await fill(selector,v);
    await wait("!document.querySelector('.busy')&&document.querySelector("+key+")?.value==="+JSON.stringify(v));
  }
  console.log("PASS",selector,values.length);
}
async function panels(name) {
  await js("document.querySelectorAll('main details').forEach(d=>d.open=true)");
  await wait("!!document.querySelector('.fields')");
  await js("document.querySelectorAll('.fields details').forEach(d=>d.open=true)");
  await sleep(180);
  await js("document.querySelector('.fields').scrollIntoView({block:'start'})");
  await shot(name,"Technical details");
  await js("document.querySelectorAll('main details').forEach(d=>d.open=false)");
}
const screens = qa ? "../docs/classroom-qa" : process.env.RAILOPT_RELEASE_CHECK === "1"
  ? "../docs/screens18"
  : finalStudy ? "../docs/screens17" : "../docs/screens161";
async function shot(name, expected) {
  if (qa && ["02-timeline","03-recommendations","03-editor","04-busiest","05-predictions","06-maintenance","07-fields","08-analytics"].includes(name)) {
    for (const [target,w,h] of [["mobile",390,844],["tablet",850,1100],["projector",1280,720]]) {
      await size(w,h);
      await shot(target+"-"+name,expected);
    }
    await size(1500,1100);
  }
  await wait(has(expected) + '&&!document.querySelector(".busy")');
  if (qa) {
    const focus = Object.entries({
      "02-timeline":".occupancy","03-editor":".editor","04-busiest":".replayLocations",
      "07-fields":".fields","03-recommendations":".options .box","06-maintenance":".timeline",
      "05-graph":".evidence","05-policy":".evidence","05-predictions":"main table",
      "08-analytics":"main table",
    }).find(([key])=>name.endsWith(key));
    if (focus) await js("document.querySelector("+JSON.stringify(focus[1])+").scrollIntoView({behavior:'instant',block:'center'})");
  }
  await sleep(name === "00-home" ? 1100 : 420);
  if (qa && await js("!!document.querySelector('pre') || /\\{\\s*\"[^\"]+\":/.test(document.body.innerText)")) throw Error("Raw data at "+name);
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
  await call("Page.navigate", { url: qa ? "http://127.0.0.1:18017/" : "http://127.0.0.1:8016/" });
  await wait(has("Plan railway traffic"));
  await js("document.querySelector('.hero img').decode()");
  await shot("00-home", "Launch Controller");
  await size(390, 844);
  await shot("10-mobile-home", "Launch Controller");
  await size(850, 1100);
  await shot("11-tablet-home", "Launch Controller");
  if(qa){
    for(const id of ["overview","system","research","top"]){
      await js("document.querySelector('a[href=\"#"+id+"\"]').click()");
      await wait("location.hash==='#"+id+"'&&!!document.getElementById('"+id+"')");
    }
  }
  await size(1500, 1100);
  if (qa) await js("document.querySelectorAll('.line button').forEach(b=>b.click())");
  await js("document.querySelectorAll('.line button')[3].click()");
  await wait(has("Check every movement"));
  await js("document.querySelector('.hero .launch').click()");
  await shot("12-login", "Sign in to your console");
  if(qa){
    await js("document.querySelector('.entry form a').click()");
    await wait(has("Plan railway traffic"));
    await js("document.querySelector('.hero .launch').click()");
    await button("Create controller account");
    await button("Back to sign in");
  }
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
  if (qa) {
    await js("document.querySelector('[aria-label=\"Refresh snapshot\"]').click()");
    await wait("!document.querySelector('.busy')");
    await fill('[placeholder="Filter train or status"]','Rajdhani');
    await shot("01-filter","Rajdhani");
    await fill('[placeholder="Filter train or status"]','');
    await js("document.querySelector('.scenarioNote summary').click()");
    await shot("01-context","Headway");
    await js("document.querySelector('.scenarioNote summary').click()");
    await js("document.querySelectorAll('g.rail').forEach(g=>g.dispatchEvent(new MouseEvent('click',{bubbles:true})))");
    await js("document.querySelectorAll('g.trainMark').forEach(g=>g.dispatchEvent(new MouseEvent('click',{bubbles:true})))");
    await wait("!!document.querySelector('.mapTools select').value");
    await js("document.querySelectorAll('.stationGroups button').forEach(b=>b.click())");
    await wait(has("Planned origin"));
    await button("Reset");
    await button("Inspect all");
    await wait(has("Conflict evidence"));
    await button("Overview");
    await size(1280,720);
    await shot("01-projector","Train register");
    await size(1500,1100);
  }
  await js("document.querySelector('.fold').click()");
  await wait("!!document.querySelector('aside.folded')");
  await js("document.querySelector('.fold').click()");
  await js("document.querySelector('[title=\"Zoom in\"]').click()");
  await wait(has("150%"));
  if (qa) await js("document.querySelector('[title=\"Zoom out\"]').click();document.querySelector('[title=\"Zoom in\"]').click()");
  await js("document.querySelector('.viewport').scrollTo(160,0)");
  await wait("document.querySelector('.viewport').scrollLeft>0");
  await button("Reset");
  await fill(".mapTools select", "TR_12423");
  await wait(has("Dibrugarh Rajdhani"));
  await wait("document.querySelector('.mapTools select').value === 'TR_12423'");
  await shot("01-selected", "Next station");
  await button("Reset");
  await wait("document.querySelector('.mapTools select').value === ''");
  await size(390, 844);
  await shot("13-mobile-console", "Train register");
  await fill(".compact select", "1");
  await wait(has("Conflict evidence"));
  await shot("15-mobile-conflicts", "Conflict evidence");
  await size(1500, 1100);
  await button("Conflicts");
  await shot("02-conflicts", "Conflict evidence");
  await js("document.querySelector('.occupancy').scrollIntoView({block:'center'})");
  await shot("02-timeline","Resource occupancy");
  if (qa) {
    await panels("02-evidence");
    await cycle('[aria-label="Conflict type"]');
    await js("document.querySelectorAll('.choices button').forEach(b=>b.click())");
    await shot("02-selection","Conflict evidence");
    await button("Overview");
    await button("Generate options");
  }
  if (!qa) {
    await button("Recommendations");
    await button("Generate options");
  }
  await shot("03-recommendations", "Accept");
  await wait(
    "Number(document.querySelector('tbody tr td:nth-child(5)').textContent)>0",
  );
  if (qa) {
    await panels("03-evidence");
    await js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent==='Accept');b.click();b.click()})()");
  } else await button("Accept");
  await wait(has("accepted")+"&&"+has(" UTC"));
  await wait("!Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='Accept')");
  await shot("03-accepted","View Audit Record");
  if (qa) await wait("document.querySelector('.decisionReceipt strong').textContent.includes('#')");
  const accepted = await js("document.querySelector('.decisionReceipt strong').textContent.split('#').pop()");
  await button("View Audit Record");
  await wait(has("Replay #"+accepted+" · accepted"));
  await shot("07-accepted","Reconstructed twin");
  if (qa) await panels("07-decision");
  await button("Recommendations");
  await button("Generate options");
  await button("Modify");
  if (qa) {
    await cycle('[name=train]');
    await cycle('[name=platform]');
    await button("Cancel");
    await button("Modify");
  }
  await fill('[name=extra]', "86400");
  await fill("textarea", "Check horizon restriction");
  await button("Validate & record");
  await wait('!!document.querySelector("[role=alert]")');
  await shot("03-withheld","Check constraints");
  await fill('[name=stop]',await js("String(document.querySelector('[name=stop]').options.length-1)"));
  await fill('[name=extra]',"1");
  await fill("textarea", "One additional second at final station");
  await js("document.querySelector('.editor').scrollIntoView({block:'center'})");
  await shot("03-editor","Modify dispatch plan");
  await button("Validate & record");
  await wait(has("modified"));
  await button("Overview");
  await shot("01-dashboard", "Review 3 options");
  if(qa){
    await button("Review 3 options");
    await wait(has("modified"));
    await button("Overview");
  }
  await size(850, 1100);
  await shot("09-tablet", "Train register");
  await size(1500, 1100);
  if (qa) {
    await button("Recommendations");
    await button("Generate options");
    await button("Reject");
    await shot("03-rejected","rejected");
  }
  await button("Simulation lab");
  if (qa) await cycle("select[name=block]");
  await js(`(() => {
    const original = window.fetch;
    window.labelCheck = {};
    window.fetch = (url, init) => {
      if (init?.body && (url.endsWith('/trial') || url.endsWith('/display'))) {
        const body = JSON.parse(init.body);
        window.labelCheck[url.split('/').pop()] = body.block ?? body.program?.requests[0].resource;
        window.sentDuration = body.duration ?? body.program?.requests[0].duration;
      }
      return original(url, init);
    };
  })()`);
  await fill('select[name="block"]', "BLK_CNB_PHD_UP");
  if(qa) await fill('[name=start]',"1400");
  await wait("document.querySelector('[name=block] option:checked').textContent === 'Kanpur Central → Phaphund · Up'");
  await button("Compare policies");
  await shot("04-simulation", "Event playback");
  await wait("window.labelCheck.trial === 'BLK_CNB_PHD_UP'");
  console.log("PASS simulation request BLK_CNB_PHD_UP");
  await wait("window.sentDuration === 1800");
  await fill('[aria-label="Scenario"]',"graph-27000");
  await wait("document.querySelector('[aria-label=Scenario]').value==='graph-27000'&&!document.querySelector('.busy')");
  await fill('[name=kind]',"none");
  await button("Compare policies");
  await wait(has("Show busiest recorded moment"));
  await js("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('busiest')).click()");
  await wait("document.querySelector('.replayLocations').open");
  await js("document.querySelector('.replayLocations').scrollIntoView({block:'center'})");
  await shot("04-busiest","Simulated locations");
  if (qa) {
    await fill('[type=range]',"1");
    await js("document.querySelectorAll('tbody button')[1].click()");
    await cycle('[name=policy]');
    await wait("!document.querySelector('.replayLocations')");
    await fill('[name=kind]',"weather");
    await button("Compare policies");
    await shot("04-weather","Event playback");
    await button("AI research");
    for (const model of ["graph","policy"]) {
      await button("Run "+model+" model");
      await wait("!document.querySelector('.busy')");
      console.log(model,await js("document.querySelector('[role=alert]')?.innerText || document.querySelector('.evidence')?.parentElement.innerText.slice(0,200)"));
      await wait(has("Research proposal"));
      await panels("05-"+model);
    }
    await cycle('[aria-label=Scenario]');
  }
  await fill('[aria-label="Scenario"]',"graph-27006");
  await wait("document.querySelector('[aria-label=Scenario]').value==='graph-27006'&&!document.querySelector('.busy')");
  await button("AI research");
  if (qa) await wait("document.querySelectorAll('main table:first-of-type tbody tr').length>=2 && !document.body.innerText.includes('Loading forecasts')");
  await shot("05-predictions", "runtime-eta");
  if(qa) await wait("[...document.querySelectorAll('button')].some(b=>b.textContent==='Run policy model'&&b.disabled)");
  await button("Maintenance");
  if (qa) await cycle("select[name=block]");
  await fill('select[name="block"]', "BLK_NDLS_GZB_DN");
  await wait("document.querySelector('[name=block] option:checked').textContent === 'New Delhi → Ghaziabad Junction · Down'");
  if (qa) {
    await fill('[name=latest]',"1300");
    await button("Plan closure");
    await shot("06-invalid","cannot fit");
    await fill('[name=latest]',"18000");
    await fill('[name=priority]',"4");
  }
  await button("Plan closure");
  await shot("06-maintenance", "Record review");
  if (qa) await panels("06-evidence");
  await wait("window.labelCheck.display === 'BLK_NDLS_GZB_DN'");
  await wait("window.sentDuration === 1800");
  console.log("PASS maintenance request BLK_NDLS_GZB_DN");
  await button("Record review");
  await wait(has("maintenance reviewed"));
  if (qa) {
    await button("Overview");
    await button("Maintenance");
    await wait("document.querySelector('[name=block]')?.value==='BLK_NDLS_GZB_DN'&&document.querySelector('[name=priority]').value==='4'");
    await fill('[name=duration]',"1200");
    await wait("!document.querySelector('.decisionReceipt')");
    console.log("PASS maintenance restore and invalidation");
  }
  await button("Audit history");
  await shot("07-audit", "Chain verified");
  if (qa) {
    await fill('[type=search]',"rejected");
    await wait("document.querySelector('tbody tr').textContent.includes('rejected')");
    await button("Replay");
    await wait(has("Reconstructed twin"));
    await shot("07-rejected","rejected");
    await fill('[type=search]',"modified");
    await button("Replay");
    await shot("07-modified","verified weighted delay");
    await fill('[type=search]',"");
  }
  await wait("document.querySelector('tbody tr').textContent.includes('maintenance reviewed')");
  await button("Older records");
  await wait("document.querySelector('tbody').textContent.includes('displayed')");
  await button("Newer records");
  await wait("document.querySelector('tbody tr').textContent.includes('maintenance reviewed')");
  await button("Replay");
  await wait(has("Reconstructed twin"));
  await js("document.querySelector('main details:last-of-type').parentElement.scrollIntoView({block:'center'})");
  await shot("07-replay", "Presented evidence");
  if (qa) await panels("07-fields");
  for (const fmt of ["JSON", "CSV"]) {
    await button("Export " + fmt);
    const path = join(profile, "railopt-audit." + fmt.toLowerCase());
    for (let i = 0; i < 100 && !existsSync(path); i++) await sleep(150);
    const content = readFileSync(path, "utf8");
    if (qa && fmt==="JSON") {
      const events=JSON.parse(content);
      const event=events.find(x=>String(x.sequence)===accepted);
      if(event?.kind!=="accepted" || events.filter(x=>x.kind==="accepted"&&x.controller===event.controller).length!==1)
        throw Error("Unexpected acceptance count");
      console.log("PASS single acceptance after double click",accepted);
    }
    if (
      !content.includes("maintenance_reviewed") ||
      !content.includes("accepted")
    )
      throw Error("Missing export evidence");
    console.log("PASS verified " + fmt + " download");
  }
  await button("Analytics");
  await shot("08-analytics", "CP-SAT");
  if (qa) {
    await wait(has("Audit verification"));
    const n=await js("document.querySelectorAll('.tools button[aria-pressed]').length");
    for(let i=0;i<n;i++){
      await js("document.querySelectorAll('.tools button[aria-pressed]')["+i+"].click()");
      await wait("document.querySelectorAll('.tools button[aria-pressed]')["+i+"].getAttribute('aria-pressed')==='true'");
    }
    console.log("PASS analytics controls",n);
    await button("Weighted delay (priority-hours)");
  }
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
  if (qa) {
    await js("document.querySelector('aside .brand').click()");
    await wait(has("Plan railway traffic"));
    await js("document.querySelector('.hero .launch').click()");
    await wait(has("Train register"));
    console.log("PASS authenticated launch");
  }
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
