// Run after installing the optional audit tooling under .console16.
import { randomUUID } from "node:crypto";
import { writeFileSync } from "node:fs";
import lighthouse from "../.console16/node_modules/lighthouse/core/index.js";
import desktop from "../.console16/node_modules/lighthouse/core/config/desktop-config.js";
import puppeteer from "../.console16/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const host = "http://127.0.0.1:8016/";
const browser = await puppeteer.launch({
  executablePath:
    process.env.CHROME_PATH ||
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--disable-background-networking", "--disable-gpu"],
});
try {
  const page = await browser.newPage();
  const response = await fetch(host + "api/v1/auth/register", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      username: "audit_" + randomUUID().slice(0, 8),
      password: randomUUID(),
    }),
  });
  if (!response.ok) throw Error("Registration failed");
  const { access_token } = await response.json();
  const rows = [];
  for (const [name, path, expected] of [
    ["home", "", "Plan railway traffic"],
    ["dashboard", "#/controller/overview", "Train register"],
    ["analytics", "#/controller/analytics", "metrics_summary.csv"],
  ]) {
    await page.goto("about:blank");
    if (name === "dashboard")
      await page.evaluateOnNewDocument((token) => {
        if (location.origin === "http://127.0.0.1:8016")
          sessionStorage.setItem("rail16", token);
      }, access_token);
    const { lhr } = await lighthouse(
      host + path,
      {
        disableStorageReset: true,
        onlyCategories: [
          "performance",
          "accessibility",
          "best-practices",
          "seo",
        ],
        logLevel: "error",
      },
      desktop,
      page,
    );
    if (
      !(await page.evaluate(
        (text) =>
          document.body.innerText.toLowerCase().includes(text.toLowerCase()),
        expected,
      ))
    )
      throw Error("Wrong page " + name);
    const row = {
      name,
      version: lhr.lighthouseVersion,
      time: lhr.fetchTime,
      url: lhr.finalDisplayedUrl,
      scores: Object.fromEntries(
        Object.entries(lhr.categories).map(([k, v]) => [
          k,
          Math.round(v.score * 100),
        ]),
      ),
      metrics: Object.fromEntries(
        [
          "first-contentful-paint",
          "largest-contentful-paint",
          "total-blocking-time",
          "cumulative-layout-shift",
          "speed-index",
        ].map((k) => [k, lhr.audits[k].numericValue]),
      ),
      failures: lhr.categories.accessibility.auditRefs
        .filter((x) => lhr.audits[x.id].score === 0)
        .map((x) => x.id),
    };
    console.log(row);
    rows.push(row);
    writeFileSync(
      "../docs/screens161/lighthouse.json",
      JSON.stringify(rows, null, 2),
    );
  }
} finally {
  await browser.close();
}
