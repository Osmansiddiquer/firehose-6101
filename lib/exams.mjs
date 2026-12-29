/* The exam page. MIT's past exams are linked, not copied: they have no open licence.
 *
 * Our own exam is locked until FIREHOSE_EXAM_URL holds its https address. This repository
 * is public, so never put the exam or its address in here. */
const MIT = "https://py.mit.edu/_static/";
const MIDTERMS = [["Spring 2026", "fall26", "s26"], ["Spring 2025", "fall26", "s25"], ["Spring 2024", "fall26", "s24"], ["Fall 2023", "spring26", "f23"]]
  .map(([term, from, id]) => ({term, time: "1 hour 50 minutes", file: `${from}/midterm_info/${id}-exam1`}));
const FINALS = [["Spring 2026", "fall26", "s26"], ["Fall 2025", "fall26", "f25", "Different format"], ["Spring 2025", "fall26", "s25"],
  ["Fall 2024", "fall26", "f24", "Different format"], ["Spring 2024", "fall26", "s24"], ["Fall 2023", "spring26", "f23"]]
  .map(([term, from, id, note]) => ({term, note, time: "3 hours", file: `${from}/final_info/${id}-final`}))
  .concat({term: "Spring 2023 (Exam 2)", note: "Does not cover the material from the midterm", time: "2 hours", file: "spring26/final_info/s23-exam2"});

const questions = list => `<ul>${list.map(x => `<li><a href="${MIT}${x.file}.pdf">${x.term}</a>: ${x.time}${x.note ? `. ${x.note}.` : ""}</li>`).join("\n")}</ul>`;
const answers = (list, kind) => `<details><summary>Answers to the ${kind}</summary><ul>${list.map(x => `<li><a href="${MIT}${x.file}-answers.pdf">Answers: ${x.term}</a></li>`).join("\n")}</ul></details>`;

const OPEN = "<!-- our exam -->";
const body = `<center><h1 class="cs_content_header">Exams</h1></center>
<h2>Firehose exam</h2>
${OPEN}
<h2>Past exams from MIT</h2>
<p>These are real 6.101 exams from earlier semesters. They are PDF files on MIT's site.</p>
<p>Try each one as if it was the real exam: on paper, within the time limit, and without notes, a computer or a phone. Look at the answers only after that.</p>
<h3>Midterms</h3>
<p>The midterm covers weeks 0 to 5. Some of these exams also have questions about recursion, because it was taught earlier in those semesters.</p>
${questions(MIDTERMS)}
<h3>Final exams</h3>
<p>The final exam covers everything, but most of it is about the weeks after the midterm.</p>
${questions(FINALS)}
<h3>Answers</h3>
<p>The answers have no explanations, and many questions have more than one correct answer. If you do not understand why an answer is right, or if you have a different one, ask in the <strong>6-3 group</strong>.</p>
${answers(MIDTERMS, "midterms")}
${answers(FINALS, "final exams")}
`;

/* Add /fall26/exams, made from the page with the list of labs, and a menu entry on every page. */
export function addExams(pages) {
  const labs = pages["/fall26/labs"], open = '<div class="cs_page_body" role="main">';
  const start = labs.indexOf(open) + open.length, end = labs.indexOf('<script type="text/javascript">', start);
  if (start < open.length || end < 0) throw Error("The page with the list of labs has changed.");
  pages["/fall26/exams"] = labs.slice(0, start) + "\n" + body + labs.slice(end)
    .replace("this_path = '/fall26/labs'", "this_path = '/fall26/exams'").replace("['fall26', 'labs']", "['fall26', 'exams']");
  pages["/fall26/exams"] = pages["/fall26/exams"].replace("<title>Lab Assignments", "<title>Exams").replaceAll('<a href="/fall26/labs">labs</a>', '<a href="/fall26/exams">exams</a>');
  const home = '<li><a href="/fall26/labs">Lab Assignments</a></li>';
  if (!pages["/fall26"].includes(home)) throw Error("The home page has changed.");
  pages["/fall26"] = pages["/fall26"].replace(home, home + '<li><a href="/fall26/exams">Exams</a></li>');
  for (const path in pages) pages[path] = pages[path].replace(/(<a class="cs_top_menu_item menu-submenu" href="\/fall26\/)labs("[^>]*>)Labs<\/a>/, (all, a, b) => `${all}\n${a}exams${b}Exams</a>`);
}

/* The address of our own exam, or null while it is locked. */
export function examAddress(env) {
  try {
    const url = new URL(env.FIREHOSE_EXAM_URL);
    return url.protocol === "https:" && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}

/* The page as it is now: locked or open. */
export const showExam = (html, env) => html.replace(OPEN, examAddress(env)
  ? '<p><a href="/fall26/exams/firehose">Open the Firehose exam</a></p>'
  : '<p><span class="fh-state"><span aria-hidden="true">🔒</span> Locked</span> <a role="link" aria-disabled="true">Firehose exam</a></p>\n<p>This is our own exam. It is not open yet. The link will work here when it opens.</p>');
