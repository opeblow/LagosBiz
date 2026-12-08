import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const baseUrl = process.env.ATLAS_BASE_URL ?? "http://localhost:8787";
const output = new URL("../docs/screenshots/", import.meta.url);
await mkdir(output, { recursive: true });

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const failures = [];
page.on("pageerror", (error) => failures.push(error.message));

const summaryResponse = await fetch(new URL("/api/summary", baseUrl));
assert.equal(summaryResponse.status, 200, "summary API must be available before screenshot capture");
const summary = await summaryResponse.json();
assert.equal(summary.snapshot.observations, 748, "screenshots must use the retained OSM snapshot");
assert.equal(summary.categories.length, 6);
assert.equal(summary.clusters.length, 3);

for (const [route, filename] of [
  ["/", "atlas-landing.png"],
  ["/explore", "atlas-explore.png"],
  ["/patterns", "atlas-patterns.png"],
  ["/method", "atlas-method.png"],
]) {
  const response = await page.goto(new URL(route, baseUrl).toString(), { waitUntil: "domcontentloaded" });
  if (!response?.ok()) throw new Error(`${route} returned HTTP ${response?.status()}`);
  await page.locator("h1").first().waitFor();
  if (route === "/") {
    await page.waitForFunction(() => document.querySelector(".hero-proof b")?.textContent?.includes("748"));
  } else if (route === "/explore") {
    await page.waitForFunction(() => document.querySelector(".map-record-count b")?.textContent === "748");
  } else if (route === "/patterns") {
    await page.locator(".cluster-card").first().waitFor();
  } else {
    await page.locator(".record-row").first().waitFor();
  }
  await page.waitForTimeout(250);
  await page.screenshot({ path: fileURLToPath(new URL(filename, output)), fullPage: true });
  console.log(`${route} → docs/screenshots/${filename}`);
}

await page.goto(new URL("/explore", baseUrl).toString(), { waitUntil: "domcontentloaded" });
await page.locator(".map-point").first().waitFor();
await page.getByRole("button", { name: "Zoom in" }).click();
await page.getByRole("button", { name: "Zoom out" }).waitFor();
await page.locator(".map-point").first().dispatchEvent("click");
await page.locator(".assignment-explain").waitFor();
await page.getByLabel("Filter by business category").selectOption("bank");
await page.waitForFunction(() => document.querySelector(".map-record-count b")?.textContent === "202");
await page.getByRole("button", { name: "Density" }).click();
await page.locator(".density-scale").waitFor();
console.log("Interaction checks: marker explanation, category filter, density layer");

await page.setViewportSize({ width: 390, height: 844 });
await page.goto(new URL("/", baseUrl).toString(), { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => document.querySelector(".hero-proof b")?.textContent?.includes("748"));
await page.waitForTimeout(300);
await page.screenshot({ path: fileURLToPath(new URL("atlas-mobile.png", output)), fullPage: true });
const hasHorizontalOverflow = await page.evaluate(
  () => document.documentElement.scrollWidth > window.innerWidth,
);
console.log(`Mobile layout horizontal overflow: ${hasHorizontalOverflow}`);
await browser.close();

if (failures.length) throw new Error(`Browser errors:\n${failures.join("\n")}`);
if (hasHorizontalOverflow) throw new Error("The 390px mobile layout overflows horizontally.");
