#!/usr/bin/env node
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const runtimeRoot = process.env.CONTENT_STUDIO_NODE_MODULES;
const requireFrom = createRequire(runtimeRoot ? path.join(runtimeRoot, "..", "package.json") : import.meta.url);
const { chromium } = requireFrom("playwright");

const args = process.argv.slice(2);
const input = args.find((value) => !value.startsWith("--"));
const outputIndex = args.indexOf("--output-dir");
const outputValue = outputIndex >= 0 ? args[outputIndex + 1] : process.env.CONTENT_STUDIO_OUTPUT_DIR;
if (!input || !outputValue) {
  console.error(JSON.stringify({ok: false, error: "usage: render-social-deck.mjs <index.html> --output-dir <dir>"}));
  process.exit(2);
}

const htmlPath = path.resolve(input);
const outputDir = path.resolve(outputValue);
if (!fs.existsSync(htmlPath)) {
  console.error(JSON.stringify({ok: false, error: `input not found: ${htmlPath}`}));
  process.exit(2);
}
fs.mkdirSync(outputDir, {recursive: true});

const browser = await chromium.launch({
  executablePath: process.env.CONTENT_STUDIO_CHROMIUM_PATH || undefined,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"],
});
try {
  const page = await browser.newPage({viewport: {width: 2300, height: 1700}, deviceScaleFactor: 1});
  await page.goto(pathToFileURL(htmlPath).href, {waitUntil: "domcontentloaded"});
  await page.waitForTimeout(1000);
  const sections = await page.$$("section.poster");
  if (!sections.length) throw new Error("no section.poster elements found");
  const files = [];
  for (let index = 0; index < sections.length; index += 1) {
    const metadata = await sections[index].evaluate((element, sectionIndex) => ({
      id: element.id || element.dataset.id || `card-${sectionIndex + 1}`,
      width: element.clientWidth,
      height: element.clientHeight,
    }), index);
    const safeId = metadata.id.replace(/[^A-Za-z0-9._-]+/g, "-");
    const output = path.join(outputDir, `${String(index + 1).padStart(2, "0")}-${safeId}.png`);
    await sections[index].screenshot({path: output, animations: "disabled"});
    files.push({path: output, width: metadata.width, height: metadata.height});
  }
  console.log(JSON.stringify({ok: true, input: htmlPath, output_dir: outputDir, files}, null, 2));
} catch (error) {
  console.error(JSON.stringify({ok: false, error: error instanceof Error ? error.message : String(error)}));
  process.exitCode = 1;
} finally {
  await browser.close();
}
