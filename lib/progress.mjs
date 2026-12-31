/* The Progress page, and what "done" means for each reading and lab.
 *
 * A student's record holds only which parts are done, never answers or code:
 *   {solved: {slug: [question ids]}, tests: {slug: most tests passed in one run}, read: [slugs]} */
import {READING_PAGES} from "./readings.mjs";
import {LAB_PAGES, labFile} from "./labs.mjs";

const plain = html => html.replace(/<a class="cs_permalink"[\s\S]*?<\/a>/g, "").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();

/* The sections of a page that have questions: [{id, title, questions}]. */
function sections(html) {
  const found = [];
  let id = "", title = "The beginning";
  for (const m of html.matchAll(/<h[2-4][^>]*>([\s\S]*?)<\/h[2-4]>|data-(?:fh-practice|picture-check)="(\w+)"/g)) {
    if (m[1] !== undefined) {
      const link = /class="cs_permalink" href="#([^"]+)"/.exec(m[1]);
      if (link) [id, title] = [link[1], plain(m[1])];
    } else if (found.at(-1)?.id === id) found.at(-1).questions.push(m[2]);
    else found.push({id, title, questions: [m[2]]});
  }
  return found;
}

/* Everything on the index pages for labs and readings, in order. */
export function makeCourse(indexes) {
  const course = [];
  for (const html of indexes)
    for (const [, week, path, kind, slug, title] of html.matchAll(/<li>(?:Week (\d+): )?<a href="(\/fall26\/(labs|readings)\/(\w+))">([^<]+)<\/a><\/li>/g)) {
      const lab = kind === "labs", page = (lab ? LAB_PAGES : READING_PAGES)[path];
      const tests = lab ? labFile(`/lab-files/${slug}/cases.py`).data.toString().match(/^@test\("/gm).length : 0;
      course.push({slug, path, title, kind, week: week === undefined ? null : Number(week), tests, sections: sections(page)});
    }
  return course;
}

/* A record made only of things that exist in the course. `records` are joined: done stays done. */
export function joinRecords(course, ...records) {
  const out = {solved: {}, tests: {}, read: []};
  for (const {slug, tests, sections} of course) {
    const questions = sections.flatMap(s => s.questions);
    const solved = questions.filter(q => records.some(r => Array.isArray(r?.solved?.[slug]) && r.solved[slug].includes(q)));
    const best = Math.max(0, ...records.map(r => r?.tests?.[slug]).filter(n => Number.isSafeInteger(n) && n >= 0 && n <= tests));
    if (solved.length) out.solved[slug] = solved;
    if (best) out.tests[slug] = best;
    if (!questions.length && !tests && records.some(r => Array.isArray(r?.read) && r.read.includes(slug))) out.read.push(slug);
  }
  return out;
}

/* How far a student is with one lab or reading. tracker.js has the same rule for the student's own page. */
export function judge(item, record) {
  const solved = record.solved[item.slug] || [], best = record.tests[item.slug] || 0;
  const total = item.sections.flatMap(s => s.questions).length;
  const complete = !item.tests && !total ? record.read.includes(item.slug) : best === item.tests && solved.length === total;
  return {solved, best, total, state: complete ? "Complete" : solved.length || best ? "In progress" : "Not started"};
}

const table = (items, lab) => `<table class="fh-table fh-left fh-progress"><thead><tr>${items[0].week === null ? "" : "<th>Week</th>"}<th>${lab ? "Lab" : "Reading"}</th>${lab ? "<th>Tests</th>" : ""}<th>Questions</th><th>Status</th></tr></thead><tbody>
${items.map(x => `<tr data-progress="${x.slug}">${x.week === null ? "" : `<td data-label="Week">${x.week}</td>`}<td><a href="${x.path}">${x.title}</a></td>${lab ? '<td data-tests data-label="Tests:"></td>' : ""}<td data-questions data-label="Questions:"></td><td data-state></td></tr>`).join("\n")}
</tbody></table>`;

const page = course => {
  const labs = course.filter(x => x.kind === "labs"), readings = course.filter(x => x.kind === "readings");
  return `<center><h1 class="cs_content_header">Progress</h1></center>
<p>This page shows what you have completed, and what is still left to do.</p>
<div data-progress-summary role="status"><p>Loading…</p></div>
<h2>Your name</h2>
<p>Your instructor can see how far everybody is, so that they can help. They see your name and what you have completed on this page, but never your answers or your code.</p>
<form data-name-form><p><label>Name <input name="name" maxlength="60" autocomplete="name"></label> <button>Save</button> <span role="status"></span></p></form>
<p data-name-label></p>
<h2>Labs</h2>
<p>A lab is complete when all its tests have passed in one run on this site, and all the questions on its page are solved. If you work on your own computer, open your file on the lab page and run the tests there, too.</p>
${table(labs, true)}
<h2>Readings</h2>
<p>A reading is complete when all its questions are solved. If a reading has no questions, press <strong>I have read this</strong> at the end of it.</p>
${table(readings.filter(x => x.week !== null))}
<h3>General readings</h3>
<p>These do not belong to a week. Read them when you need them.</p>
${table(readings.filter(x => x.week === null))}
<h2>Your recovery key</h2>
<p>With this key, you get your progress back on another device, or if you are logged out. Copy it now, and keep it in a safe and private place. Your code and your answers are saved only in this browser, so download a copy of every <code>lab.py</code>.</p>
<p><button data-recovery="" type="button">Show my recovery key</button> <code data-recovery-value=""></code></p>
<h2>Saved test runs</h2>
<p>These are the test results that you saved with <strong>Save to Progress</strong>.</p>
<div data-firehose-progress=""><p>Loading…</p></div>
`;
};

const SCRIPT = '<link rel="stylesheet" href="/assets/readings.css"><script defer src="/assets/login.js"></script><script defer src="/assets/tracker.js"></script>';

/* The older pages with the progress added: /fall26/progress, the home page and both index pages. */
export function addProgress(pages, course) {
  const out = {};
  const old = pages["/fall26/progress"], open = '<div class="cs_page_body" role="main">';
  const start = old.indexOf(open) + open.length, end = old.indexOf('<script type="text/javascript">', start);
  if (start < open.length || end < 0) throw Error("The progress page has changed.");
  out["/fall26/progress"] = old.slice(0, start) + "\n" + page(course) + old.slice(end);
  for (const path of ["/fall26/labs", "/fall26/readings"]) out[path] = pages[path];
  const home = pages["/fall26"], from = home.indexOf("<p>Pick a lab,"), to = home.indexOf("</p>", from);
  if (from < 0) throw Error("The home page has changed.");
  out["/fall26"] = home.slice(0, from) + '<p>Every week has a reading and a lab. Start with the reading, and then do the lab. You can write and test your code on this site, or on your own computer. There are no deadlines. Your <a href="/fall26/progress">Progress</a> page shows what you have completed, and what is still left.' + home.slice(to);
  for (const path in out) out[path] = out[path].replace("</head>", () => SCRIPT + "</head>");
  return out;
}
