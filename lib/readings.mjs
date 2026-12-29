/* Reading pages, built from the plain files in content/. Edit those, not this. */
import {readFileSync, readdirSync} from "node:fs";
import {readFile} from "node:fs/promises";
import {fileURLToPath} from "node:url";
import path from "node:path";

const CONTENT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "content");
const text = (...parts) => readFileSync(path.join(CONTENT, ...parts), "utf8");
const script = name => ({type: "text/javascript; charset=utf-8", text: text("web", name)});

const LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/";
const credit = (slug, title) => `<footer class="fh-credit"><h2>Source and license</h2>
<p>Adapted from <a href="https://py.mit.edu/fall26/readings/${slug}">${title}</a> by the MIT 6.101 course staff, licensed under
<a href="${LICENSE}">CC BY-SA 4.0</a>. Figures and videos come from the same source unless noted. This version is shared under the same license.
Changes: layout, interactive controls, answer checks and explanations, removal of term deadlines, and some new passages and figures.
Firehose is not affiliated with MIT.</p></footer>`;

function build() {
  const shell = text("shell.html");
  const pages = {};
  for (const file of readdirSync(path.join(CONTENT, "readings")).sort()) {
    const slug = path.basename(file, ".html");
    const body = text("readings", file);
    const title = /<h1[^>]*>([\s\S]*?)<\/h1>/.exec(body)[1].replace(/<[^>]+>/g, "").trim();
    const values = {slug, title, section: "readings", extra: "", body: body + credit(slug, title)};
    pages["/fall26/readings/" + slug] = shell.replace(/\{\{(\w+)\}\}/g, (_, name) => values[name]);
  }
  return pages;
}

export const READING_PAGES = build();
export const READING_ASSETS = {
  "/assets/readings.css": {type: "text/css; charset=utf-8", text: text("web", "readings.css")},
  "/assets/readings.js": script("readings.js"),
  "/assets/python.js": script("python.js"),
  "/assets/lab.js": script("lab.js"),
  "/assets/lab.css": {type: "text/css; charset=utf-8", text: text("web", "lab.css")},
  "/assets/reading-runner.js": script("reading-runner.js"),
  "/assets/reading-answers.json": {type: "application/json; charset=utf-8", text: text("answers.json")},
  "/assets/grader/meter.py": {type: "text/plain; charset=utf-8", text: text("grader", "meter.py")},
  "/assets/grader/readings.py": {type: "text/plain; charset=utf-8", text: text("grader", "readings.py")},
};

const TYPES = {
  ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".mp4": "video/mp4",
  ".py": "text/plain; charset=utf-8", ".txt": "text/plain; charset=utf-8",
};

/* A file under content/media, or null. Safari only plays video served with ranges. */
export async function media(route, range) {
  const type = TYPES[path.extname(route)];
  if (!type || !/^\/media(\/[\w-]+)+\.\w+$/.test(route)) return null;
  let data;
  try { data = await readFile(path.join(CONTENT, route)); } catch { return null; }
  const headers = {"accept-ranges": "bytes"};
  const match = /^bytes=(\d*)-(\d*)$/.exec(range || "");
  if (!match || (!match[1] && !match[2])) return {data, type, status: 200, headers};
  const start = match[1] ? Number(match[1]) : Math.max(0, data.length - Number(match[2]));
  const end = match[1] && match[2] ? Math.min(Number(match[2]), data.length - 1) : data.length - 1;
  if (start > end) return {data: null, type, status: 416, headers: {...headers, "content-range": `bytes */${data.length}`}};
  return {data: data.subarray(start, end + 1), type, status: 206,
    headers: {...headers, "content-range": `bytes ${start}-${end}/${data.length}`}};
}
