/* Lab pages and starter files, built from the plain files in content/labs/. */
import {existsSync, readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {crc32} from "node:zlib";

const CONTENT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "content");
const LABS = path.join(CONTENT, "labs");
const KIT = ["labkit.py", "labs.py", "meter.py", "test.py"];
const escape = text => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

/* <question id kind> prompt <option>…</option> </question> becomes an exercise box. */
export function expandQuestions(html) {
  return html.replace(/<question id="(\w+)" kind="(\w+)">([\s\S]*?)<\/question>/g, (_, id, kind, inner) => {
    const options = [...inner.matchAll(/<option>([\s\S]*?)<\/option>/g)].map(m => m[1]);
    const starter = /<starter>([\s\S]*?)<\/starter>/.exec(inner)?.[1] ?? "";
    const prompt = inner.replace(/<(option|starter)>[\s\S]*?<\/\1>/g, "").trim();
    const field = kind === "program"
      ? `<textarea id="fh_${id}" rows="6" aria-labelledby="prompt_${id}" data-fh-answer autocapitalize="none" autocomplete="off" spellcheck="false">${starter}</textarea>`
      : kind === "text"
      ? `<input type="text" id="fh_${id}" size="50" aria-labelledby="prompt_${id}" data-fh-answer autocomplete="off" spellcheck="false">`
      : options.map((option, i) => `<div class="fh-practice-option"><input type="${kind}" name="fh_${id}" id="fh_${id}_${i}" value="${i}" data-fh-answer autocomplete="off"><label for="fh_${id}_${i}">${option}</label></div>`).join("\n");
    return `<div class="question" data-fh-practice="${id}" data-fh-kind="${kind}"><div role="group" aria-labelledby="prompt_${id}">
<div id="prompt_${id}">${prompt}</div>
${field}</div>
<div class="fh-controls"><button type="button" data-fh-check>Check answer</button> <span data-fh-status role="status"></span></div>
<div data-fh-feedback role="status" aria-live="polite"></div></div>`;
  });
}

/* Put a table of contents under the title, made from the numbered h2 and h3 headings. */
export function addContents(html) {
  const sections = [], used = new Set();
  const body = html.replace(/<h([23])>(\d[\s\S]*?)<\/h\1>/g, (_, level, label) => {
    const plain = label.replace(/<[^>]+>/g, "");
    const base = "_" + plain.replace(/^[\d.)\s]+/, "").toLowerCase().replace(/&\w+;/g, "").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
    let id = base;
    for (let n = 2; used.has(id); n++) id = `${base}_${n}`;
    used.add(id);
    const link = `<a href="#${id}">${label}</a>`;
    if (level === "2") sections.push({link, inner: []});
    else sections.at(-1).inner.push(link);
    return `<h${level} id="${id}">${label}<a class="cs_permalink" href="#${id}" aria-label="Link to this section">§</a></h${level}>`;
  });
  const list = sections.map(({link, inner}) => `<li>${link}${inner.length ? `<ul>${inner.map(item => `<li>${item}</li>`).join("")}</ul>` : ""}</li>`).join("\n");
  return body.replace("</h1>", () => `</h1>\n<nav class="lab-contents" aria-labelledby="contents"><h2 id="contents">Table of Contents</h2>\n<ul>${list}</ul></nav>`);
}

/* A second file that the student writes, such as test_files/map_filter_reduce.scm. */
const secondFile = (name, starter) => {
  const short = name.split("/").pop();
  return `<div class="lab-second" data-second-file="${name}"><div class="lab-bar"><strong>${name}</strong> <span role="status"></span>
<span class="lab-file-actions"><button type="button" data-second-download>Download</button>
<label class="lab-upload">Open a file<input type="file" accept=".${short.split(".").pop()},text/plain" data-second-upload></label>
<button type="button" data-second-reset>Reset</button></span></div>
<textarea aria-label="Code for ${short}" spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" rows="14">${escape(starter)}</textarea></div>
`;
};

const workspace = (slug, starter, from, second) => `<section id="workspace" class="lab-workspace" data-lab="${slug}">
<div class="lab-bar"><strong>lab.py</strong> <span data-lab-saved role="status"></span>
<span class="lab-file-actions"><button type="button" data-lab-download>Download lab.py</button>
${from ? `<button type="button" data-lab-import="${from}">Bring in my earlier code</button>
` : ""}<label class="lab-upload">Open a file<input type="file" accept=".py,text/x-python" data-lab-upload></label>
<button type="button" data-lab-reset>Reset</button></span></div>
<div class="lab-editor"><pre aria-hidden="true"><code></code></pre><textarea aria-label="Code for lab.py" spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off">${escape(starter)}</textarea></div>
<p class="lab-hint">Tab indents. To leave the editor with the keyboard, press Escape, then Tab.</p>
${second || ""}<div class="fh-controls"><label>Tests <select data-lab-part><option value="">All parts</option></select></label>
<button type="button" data-lab-test>Run tests</button> <button type="button" data-lab-run>Run lab.py</button>
<button type="button" data-lab-stop hidden>Stop</button> <span data-lab-status role="status"></span></div>
<div data-lab-results></div>
</section>`;

/* Parts that every lab after the first one shares. */
const sharedParts = (html, slug, first) => html
  .replace("<lab-start></lab-start>", () => `<p>Write your code in <code>lab.py</code>, either in the <a href="#workspace">editor at the bottom</a> or on your computer. <a href="/lab-files/${slug}.zip" download>Download the lab files</a> to work on your computer. The tests are the same.</p>
<p>As always, <strong>run the tests often</strong>. Change one small thing, run the tests for the part you are working on, and read the first failure. When a part is finished, run everything:</p>
<table class="fh-table fh-left"><tr><th>On your computer</th><th>On this page</th></tr>
<tr><td><code>pytest -x -k part1 test.py</code></td><td>Choose ${first}, then <strong>Run tests</strong></td></tr>
<tr><td><code>pytest test.py</code></td><td>Choose All parts, then <strong>Run tests</strong></td></tr></table>
<p>If any of this is new, look back at <a href="/fall26/labs/image_processing#_testing_with_pytest">the first lab</a>, which explains pytest slowly.</p>`)
  .replace("<lab-finish></lab-finish>", `<p><strong>Before you call it finished</strong>:</p>
<ol>
<li>Run the <strong>full</strong> set of tests one last time: <code>pytest test.py</code> on your computer, or <strong>All parts</strong> here. Do this even if you only changed a comment.</li>
<li>Check that the last line says that every test passed.</li>
<li>If you worked on your computer, bring your file here with <strong>Open a file</strong>, and run the tests again.</li>
<li>Look at your <a href="/fall26/progress">Progress</a> page. It shows what is still left. To keep this test result with all its details, press <strong>Save to Progress</strong>.</li>
</ol>`)
  .replace("<lab-gui></lab-gui>", '<div class="lab-gui" data-lab-gui><button type="button">Start</button> <span role="status"></span><div></div><pre class="fh-output" hidden></pre></div>')
  .replace("<lab-credit></lab-credit>", `${html.includes("/readings/style") ? "" : `<p>Look at your style together, too: comments where they help, no code that is there twice, and helper functions with clear names. The reading on <a href="/fall26/readings/style">style</a> has good advice.</p>
`}<footer class="fh-credit"><p>This lab and its tests were written for Firehose. It asks for the same functions as MIT's 6.101 lab of the same name, but the text, code and tests are not MIT's, and Firehose is not affiliated with MIT.</p></footer>`)
  .replace(/<ask>([\s\S]*?)<\/ask>/g, '<aside class="fh-ask">$1</aside>');

const listFiles = (dir, prefix = "") => readdirSync(path.join(dir, prefix), {withFileTypes: true}).flatMap(entry => {
  const name = prefix + entry.name;
  if (entry.name.startsWith("__")) return [];
  return entry.isDirectory() ? listFiles(dir, name + "/") : [name];
}).sort();

const readme = (title, first) => `${title}

1. Write your code in lab.py.
2. Run the tests with:           pytest test.py
   Run only the first part with: pytest -k part1 test.py${first === "Part 1" ? "" : `   (its name is ${first})`}
   Stop at the first failure:    pytest -x test.py
   Without pytest, use:          python3 test.py
3. Run your own experiments with: python3 lab.py
4. Before you say you are done, run every test once more: pytest test.py

You need Python 3.10 or newer. The tests are in cases.py. labkit.py, labs.py and meter.py
are the tools that load pictures and run the tests; you do not need to edit them.
`;

const labs = new Map();
export const LAB_PAGES = {};
const shell = readFileSync(path.join(CONTENT, "shell.html"), "utf8");
for (const slug of readdirSync(LABS).sort()) {
  const dir = path.join(LABS, slug);
  if (!existsSync(path.join(dir, "lab.html"))) continue;
  const html = readFileSync(path.join(dir, "lab.html"), "utf8");
  const title = /<h1[^>]*>([\s\S]*?)<\/h1>/.exec(html)[1];
  const own = listFiles(dir).filter(name => name !== "lab.html");
  const kit = own.includes("gui.js") ? [...KIT, "server.py"] : KIT;
  const paths = new Map([...kit.map(name => [name, path.join(CONTENT, "grader", name)]), ...own.map(name => [name, path.join(dir, name)])]);
  const first = /^@test\("([^"]+)"/m.exec(readFileSync(path.join(dir, "cases.py"), "utf8"))[1];
  labs.set(slug, {title, paths, first});
  const values = {slug, title, section: "labs",
    extra: '<link rel="stylesheet" href="/assets/lab.css"><script defer src="/assets/lab.js"></script>',
    body: expandPictureChecks(expandQuestions(addContents(sharedParts(html, slug, first)))).replace(/<lab-workspace(?: from="(\w+)")?(?: also="([\w/.]+)")?><\/lab-workspace>/, (_, from, also) => workspace(slug, readFileSync(paths.get("lab.py"), "utf8"), from, also && secondFile(also, readFileSync(paths.get(also), "utf8"))))};
  LAB_PAGES["/fall26/labs/" + slug] = shell.replace(/\{\{(\w+)\}\}/g, (_, name) => values[name]);
}

/* <picture-check id file width height sha>prompt</picture-check>: the student uploads a PNG,
 * and the page compares a hash of its pixels. */
function expandPictureChecks(html) {
  return html.replace(/<picture-check id="(\w+)" width="(\d+)" height="(\d+)"( color)? sha="(\w+)">([\s\S]*?)<\/picture-check>/g, (_, id, width, height, color, sha, prompt) =>
    `<div class="question lab-picture-check" data-picture-check="${id}" data-width="${width}" data-height="${height}" data-sha="${sha}"${color ? " data-color" : ""}>${prompt.trim()}
<label class="lab-upload">Choose your PNG file<input type="file" accept="image/png"></label>
<div class="fh-verdict" role="status"></div></div>`);
}

/* An uncompressed ZIP file: enough for a few small text files and pictures. */
function zip(entries) {
  const parts = [], index = [];
  let offset = 0;
  for (const [name, data] of entries) {
    const label = Buffer.from(name), info = Buffer.alloc(26);
    info.writeUInt16LE(20, 0);
    info.writeUInt16LE(0x5c21, 8);
    info.writeUInt32LE(crc32(data), 10);
    info.writeUInt32LE(data.length, 14);
    info.writeUInt32LE(data.length, 18);
    info.writeUInt16LE(label.length, 22);
    const local = Buffer.concat([Buffer.from("PK\x03\x04"), info, label, data]);
    const tail = Buffer.alloc(14);
    tail.writeUInt32LE(offset, 10);
    index.push(Buffer.concat([Buffer.from("PK\x01\x02"), Buffer.from([20, 0]), info, tail, label]));
    parts.push(local);
    offset += local.length;
  }
  const directory = Buffer.concat(index), end = Buffer.alloc(22);
  end.write("PK\x05\x06", "latin1");
  end.writeUInt16LE(entries.length, 8);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(directory.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, directory, end]);
}

/* /lab-files/<slug>/<file>, <slug>.zip with everything, or <slug>.json for the page:
 * the files it needs to run the tests, with pictures in base64. Null if unknown. */
export function labFile(route) {
  const match = /^\/lab-files\/(\w+)(?:\.(zip|json)|\/(.+))$/.exec(route), lab = match && labs.get(match[1]);
  if (!lab) return null;
  if (match[3]) {
    const file = lab.paths.get(match[3]);
    return file ? {data: readFileSync(file), type: file.endsWith(".png") ? "image/png" : file.endsWith(".js") ? "text/javascript; charset=utf-8" : file.endsWith(".pickle") ? "application/octet-stream" : "text/plain; charset=utf-8"} : null;
  }
  if (match[2] === "json") {
    const files = [...lab.paths].filter(([name]) => name !== "lab.py").map(([name, file]) => [name, readFileSync(file, /\.(png|pickle)$/.test(name) ? "base64" : "utf8")]);
    return {data: JSON.stringify(Object.fromEntries(files)), type: "application/json; charset=utf-8"};
  }
  const folder = match[1] + "/";
  const entries = [[folder + "README.txt", Buffer.from(readme(lab.title))], ...[...lab.paths].map(([name, file]) => [folder + name, readFileSync(file)])];
  return {data: zip(entries), type: "application/zip", headers: {"content-disposition": `attachment; filename="${match[1]}.zip"`}};
}
