/* The private page at /instructor that shows what each student has completed.
 *
 * It opens only with FIREHOSE_INSTRUCTOR_CODE, which is not the students' invitation code.
 * Without that setting, the page stays closed. It can only read: nothing here changes a record. */
import {joinRecords, judge} from "./progress.mjs";

const HOURS = 12;
const safe = text => String(text).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);

/* A name as the student typed it, tidied up, or null if it cannot be used. */
export function cleanName(name) {
  if (typeof name !== "string" || /\p{Cc}/u.test(name)) return null;
  const tidy = name.trim().replace(/\s+/g, " ");
  return [...tidy].length <= 60 ? tidy : null;
}
export const labelFor = id => "Student " + id.slice(0, 6);
export const progressPath = id => `firehose/progress/${id}.json`;
export const namePath = id => `firehose/names/${id}.json`;

/* ---- who may see it ---- */
const codeOf = env => {
  const code = env.FIREHOSE_INSTRUCTOR_CODE;
  return typeof code === "string" && /^[A-Za-z0-9_-]{16,128}$/.test(code) && code !== env.FIREHOSE_INVITE_CODE ? code : null;
};
const cookieName = url => url.protocol === "https:" ? "__Host-firehose-instructor" : "firehose_instructor_dev";
const setCookie = (url, value, age) => ({"set-cookie": `${cookieName(url)}=${value}; Max-Age=${age}; Path=/; HttpOnly; SameSite=Lax${url.protocol === "https:" ? "; Secure" : ""}`});
const pass = async (auth, code, until) => auth.tag(`instructor-cookie:${await auth.tag("instructor:" + code)}:${until}`);

async function allowed(req, auth, url, code, same) {
  const found = (req.headers.get("cookie") || "").split(";").map(x => x.trim()).filter(x => x.startsWith(cookieName(url) + "="));
  const m = found.length === 1 && /=(\d{1,12})\.([A-Za-z0-9_-]{43})$/.exec(found[0]);
  return !!m && Number(m[1]) > Date.now() / 1000 && same(m[2], await pass(auth, code, m[1]));
}

/* ---- the pages ---- */
const page = body => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Instructor: Firehose 6.101</title><style>
body { margin: 0; font: 16px/1.5 system-ui, sans-serif; color: #202020; } header { background: #0350ba; color: white; padding: .9rem 1.3rem; font-size: 1.25rem; }
main { max-width: 56rem; margin: 1.5rem auto; padding: 0 1rem; overflow-wrap: break-word; } input, button { font: inherit; padding: .45rem .7rem; } input { display: block; width: min(95%, 25rem); box-sizing: border-box; }
table { border-collapse: collapse; width: 100%; margin: .6rem 0; } th, td { border: 1px solid #aaa; padding: .3rem .6rem; text-align: left; vertical-align: top; }
td:first-child { overflow-wrap: anywhere; } @media (max-width: 700px) { table { font-size: .85rem; } th, td { padding: .25rem .35rem; } .student { padding: .5rem; } }
.student { border: 1px solid #aaa; border-radius: 4px; margin: .6rem 0; padding: .5rem .8rem; } summary { cursor: pointer; } .facts, small { color: #505050; font-size: .9rem; } small { display: block; }
.Complete { color: #14501f; } .In { color: #5c3c00; } .error { color: #a41621; }</style></head><body><header>Firehose 6.101</header><main>${body}</main></body></html>`;

const form = message => page(`<h1>Instructor page</h1>
<p>This page is only for the instructor. The students' invitation code does not open it.</p>
<p class="error" role="status">${safe(message)}</p>
<form method="post" action="/instructor"><p><label>Instructor code <input type="password" name="code" maxlength="128" required autocomplete="current-password"></label></p><p><button>Open</button></p></form>
<p><a href="/fall26">Back to the course</a></p>`);

const CLOSED = page(`<h1>Instructor page</h1>
<p>This page is not switched on yet. To open it, add a setting named <code>FIREHOSE_INSTRUCTOR_CODE</code> to the site, and deploy the site again.</p>
<p>The code needs at least 16 characters: letters, digits, <code>-</code> or <code>_</code>. It must be different from the students' invitation code.</p>
<p><a href="/fall26">Back to the course</a></p>`);

const time = when => when ? `<time datetime="${when.toISOString()}">${when.toISOString().slice(0, 16).replace("T", " ")} UTC</time>` : "";
const mark = state => `<span class="${state.split(" ")[0]}">${state === "Complete" ? "✓ " : ""}${state}</span>`;
const weekly = (course, kind) => course.filter(x => x.kind === kind && x.week !== null);

function row(item, record) {
  const {solved, best, total, state} = judge(item, record);
  const left = state === "Complete" ? [] : item.sections.map(s => [s.title, s.questions.filter(q => !solved.includes(q)).length]).filter(([, n]) => n);
  const counts = [item.tests && `${best} of ${item.tests} tests`, total && `${solved.length} of ${total} questions`].filter(Boolean).join("<br>");
  return `<tr><td><a href="${item.path}">${item.title}</a>${left.length ? `<small>Questions left: ${left.map(([title, n]) => `${title} (${n})`).join(", ")}</small>` : ""}</td><td>${counts || "no questions"}</td><td>${mark(state)}</td></tr>`;
}

function student(course, {name, id, when, record, broken}) {
  const title = `<strong>${name ? `<bdi>${safe(name)}</bdi>` : labelFor(id)}</strong>`;
  if (broken) return `<div class="student">${title}<br><span class="error">The saved progress could not be read. Reload the page to try again.</span></div>`;
  const facts = ["labs", "readings"].map(kind => {
    const items = weekly(course, kind);
    return `${items.filter(x => judge(x, record).state === "Complete").length} of ${items.length} ${kind} complete`;
  });
  const started = course.filter(x => judge(x, record).state !== "Not started"), rest = course.filter(x => !started.includes(x));
  return `<details class="student"><summary>${title}<br><span class="facts">${facts.join(" · ")}${when ? ` · last progress ${time(when)}` : ""}</span></summary>
${name ? `<p class="facts">Shown as ${labelFor(id)} before they gave a name.</p>` : ""}
${started.length ? `<table><thead><tr><th>Lab or reading</th><th>Done</th><th>Status</th></tr></thead><tbody>${started.map(x => row(x, record)).join("")}</tbody></table>` : ""}
${rest.length ? `<p><strong>Not started:</strong> ${rest.map(x => x.title).join(", ")}</p>` : ""}</details>`;
}

function overview(course, students) {
  const good = students.filter(x => !x.broken);
  const count = (item, state) => good.filter(x => judge(item, x.record).state === state).length;
  const lines = [...weekly(course, "labs"), ...weekly(course, "readings")].map(x => `<tr><td>${x.title}${x.kind === "labs" ? " (lab)" : ""}</td><td>${count(x, "Complete")}</td><td>${count(x, "In progress")}</td><td>${count(x, "Not started")}</td></tr>`);
  return `<h2>The whole group</h2><table><thead><tr><th></th><th>Complete</th><th>In progress</th><th>Not started</th></tr></thead><tbody>${lines.join("")}</tbody></table>`;
}

/* Everybody who has a saved name or some progress. */
export async function readStudents(course, storage) {
  const found = new Map();
  for (const kind of ["progress", "names"])
    for (const {pathname, uploadedAt} of (await storage.list(`firehose/${kind}/`)).blobs) {
      const id = /\/([0-9a-f]{32})\.json$/.exec(pathname)?.[1];
      if (!id) continue;
      if (!found.has(id)) found.set(id, {id, name: "", when: null, record: joinRecords(course), broken: false});
      const one = found.get(id);
      one[kind] = true;
      if (kind === "progress" && uploadedAt) one.when = new Date(uploadedAt);
    }
  const students = [...found.values()];
  const read = async one => {
    if (one.names) one.name = cleanName((await storage.get(namePath(one.id)).catch(() => null))?.name) || "";
    if (one.progress) try { one.record = joinRecords(course, await storage.get(progressPath(one.id))); } catch { one.broken = true; }
  };
  for (let i = 0; i < students.length; i += 20) await Promise.all(students.slice(i, i + 20).map(read));
  return students.sort((a, b) => !a.name - !b.name || a.name.localeCompare(b.name) || a.id.localeCompare(b.id));
}

const report = (course, students) => page(`<h1>Student progress</h1>
<p>${students.length} student${students.length === 1 ? "" : "s"}. Reload the page for the latest results. Select a student to see the details.</p>
<ul><li>Students can write their name on their Progress page. Until they do, you see a label such as <em>Student 3fa92c</em>, which is also on that page, so you can ask who it is.</li>
<li>Someone who logs in on a second device without their recovery key appears twice.</li>
<li>The results come from the students' own browsers. They are good for seeing who needs help, but do not use them as grades.</li></ul>
${students.map(x => student(course, x)).join("\n") || "<p>Nobody has made any progress yet.</p>"}
${students.length ? overview(course, students) : ""}
<form method="post" action="/instructor/exit"><button>Close this page on this device</button></form>
<script>document.querySelectorAll("time").forEach(x => { x.textContent = new Date(x.dateTime).toLocaleString([], {dateStyle: "medium", timeStyle: "short"}); });</script>`);

/* Answers everything under /instructor. `tools` are the helpers of app.mjs. */
export async function instructor(req, env, url, auth, course, {response, constant}) {
  const send = (body, status = 200, extra = {}) => response(req.method === "HEAD" ? null : body, "text/html; charset=utf-8", status, {"referrer-policy": "same-origin", ...extra});
  const path = url.pathname.replace(/\/+$/, ""), code = codeOf(env);
  if (!["/instructor", "/instructor/exit"].includes(path)) return send(page("<h1>Not found</h1>"), 404);
  if (!code) return send(CLOSED);
  if (req.method === "POST") {
    if (req.headers.get("origin") !== url.origin) return send(form("Open this page on the site itself and try again."), 403);
    if (path === "/instructor/exit") return send(null, 303, {location: "/instructor", ...setCookie(url, "", 0)});
    const text = await req.text(), given = text.length <= 1500 ? new URLSearchParams(text).get("code") || "" : "";
    if (!constant(await auth.tag("instructor:" + given.trim()), await auth.tag("instructor:" + code))) return send(form("That instructor code is not correct."), 403);
    const until = Math.floor(Date.now() / 1000) + HOURS * 3600;
    return send(null, 303, {location: "/instructor", ...setCookie(url, `${until}.${await pass(auth, code, until)}`, HOURS * 3600)});
  }
  if (!["GET", "HEAD"].includes(req.method)) return send(page("<h1>Method not allowed</h1>"), 405);
  if (path !== "/instructor") return send(null, 303, {location: "/instructor"});
  if (!await allowed(req, auth, url, code, constant)) return send(form(""));
  if (!env.storage) return send(page("<h1>Student progress</h1><p>Cloud progress is unavailable.</p>"), 503);
  try { return send(report(course, await readStudents(course, env.storage))); }
  catch { return send(page("<h1>Student progress</h1><p>The progress could not be loaded. Reload the page to try again.</p>"), 503); }
}
