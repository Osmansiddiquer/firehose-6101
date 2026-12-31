/* Keeps track of what the student has completed. Solved questions and test results are read
 * from this browser, joined with the record on the server, and shown on the Progress page.
 * Only what is done is sent, never answers or code. */
(() => {
  "use strict";
  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };
  const load = async (url, options) => {
    const reply = await fetch(url, options);
    if (!reply.ok) throw Object.assign(Error("Could not load " + url), {status: reply.status});
    return reply.json();
  };
  const many = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
  const ready = Promise.all([load("/assets/course.json"), load("/api/local-config")])
    .then(([course, config]) => ({course, prefix: `firehose/${config.localStorageKey}/`}));
  ready.catch(() => {});

  const stored = name => { try { return JSON.parse(localStorage.getItem(name)); } catch { return null; } };
  const questionsOf = item => item.sections.flatMap(s => s.questions);

  /* What this browser knows: the last copy from the server, and everything done since. */
  const here = ({course, prefix}) => {
    const copy = stored(prefix + "progress"), now = {solved: {}, tests: {}, read: []};
    for (const item of course) {
      const {slug} = item, before = copy?.solved?.[slug] || [];
      const solved = questionsOf(item).filter(q => {
        const saved = stored(`${prefix}${slug}/${q}`);
        return before.includes(q) || saved === 1 || saved?.solved === true;
      });
      const best = Math.max(copy?.tests?.[slug] || 0, stored(`${prefix}${slug}/tests`) || 0);
      if (solved.length) now.solved[slug] = solved;
      if (best) now.tests[slug] = Math.min(best, item.tests);
      if (copy?.read?.includes(slug) || stored(`${prefix}${slug}/read`)) now.read.push(slug);
    }
    return {now, news: JSON.stringify(now) !== JSON.stringify(copy ? {solved: copy.solved, tests: copy.tests, read: copy.read} : {solved: {}, tests: {}, read: []})};
  };

  /* Send news to the server. With `ask`, also fetch what other devices have sent. */
  let busy = Promise.resolve();
  const sync = ask => busy = busy.catch(() => {}).then(async () => {
    const info = await ready, {now, news} = here(info);
    if (!news && !ask) return now;
    const record = await load("/api/progress", news ? {method: "POST", keepalive: true, headers: {"content-type": "application/json"}, body: JSON.stringify(now)} : {});
    try { localStorage.setItem(info.prefix + "progress", JSON.stringify(record)); } catch { /* storage is blocked */ }
    return record;
  });

  const judge = (item, record) => {
    const solved = record.solved[item.slug] || [], best = record.tests[item.slug] || 0;
    const total = questionsOf(item).length, read = record.read.includes(item.slug);
    const nothing = !item.tests && !total;
    const complete = nothing ? read : best === item.tests && solved.length === total;
    return {solved, best, total, nothing, state: complete ? "Complete" : solved.length || best ? "In progress" : "Not started"};
  };
  const badge = state => el("span", {className: "fh-state fh-" + state.toLowerCase().replace(" ", "-"), textContent: (state === "Complete" ? "✓ " : "") + state});

  /* ---- the Progress page ---- */
  const summary = document.querySelector("[data-progress-summary]");
  const show = (course, record, problem) => {
    const lines = [["labs", "labs"], ["readings", "weekly readings"]].map(([kind, words]) => {
      const items = course.filter(x => x.kind === kind && x.week !== null), done = items.filter(x => judge(x, record).state === "Complete").length;
      const text = `${done} of ${items.length} ${words} complete`, bar = el("progress", {max: items.length, value: done});
      bar.setAttribute("aria-label", text);
      return el("p", {}, bar, " " + text);
    });
    if (problem) lines.push(el("p", {textContent: problem}));
    summary.replaceChildren(...lines);
    for (const item of course) {
      const row = document.querySelector(`[data-progress="${item.slug}"]`), {solved, best, total, nothing, state} = judge(item, record);
      if (!row) continue;
      if (item.tests) row.querySelector("[data-tests]").textContent = `${best} of ${item.tests}`;
      row.querySelector("[data-questions]").textContent = total ? `${solved.length} of ${total}` : "none";
      row.querySelector("[data-state]").replaceChildren(badge(state));
      row.querySelector("details")?.remove();
      if (state === "Complete" || nothing) continue;
      const list = item.sections.map(s => [s, s.questions.filter(q => !solved.includes(q)).length]).filter(([, left]) => left)
        .map(([s, left]) => el("li", {}, el("a", {href: item.path + (s.id && "#" + s.id), textContent: s.title}), `: ${many(left, "question")}`));
      if (item.tests > best) list.push(el("li", {}, el("a", {href: item.path + "#workspace", textContent: "Your code"}), best ? `: ${many(item.tests - best, "test")} did not pass in your best run` : ": no tests passed yet"));
      row.querySelector("a").after(el("details", {}, el("summary", {textContent: "What is left"}), el("ul", {}, ...list)));
    }
  };

  /* ---- the name that the instructor sees ---- */
  const nameForm = document.querySelector("[data-name-form]");
  if (nameForm) {
    const field = nameForm.elements.namedItem("name"), status = nameForm.querySelector("[role=status]");
    const showName = ({name, label}) => {
      field.value = name;
      document.querySelector("[data-name-label]").textContent = name ? `Your instructor sees you as ${name}.` : `You have not given a name yet, so your instructor sees you as ${label}.`;
    };
    load("/api/name").then(reply => { if (!field.value) showName(reply); }).catch(() => {});
    nameForm.onsubmit = async event => {
      event.preventDefault();
      status.textContent = "Saving…";
      try {
        showName(await load("/api/name", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({name: field.value})}));
        status.textContent = "Saved.";
      } catch (err) {
        if (err.status === 401) window.firehoseLoggedOut?.();
        status.textContent = "Not saved. Try again.";
      }
    };
  }

  /* ---- the lists of labs and readings ---- */
  const mark = (course, record) => {
    for (const item of course) {
      const link = document.querySelector(`.cs_page_body li > a[href="${item.path}"]`), {state} = judge(item, record);
      if (link && state !== "Not started") link.after(" ", badge(state));
    }
  };

  /* ---- a reading without questions ---- */
  const offer = async () => {
    const {course, prefix} = await ready, item = course.find(x => x.path === location.pathname.replace(/\/+$/, ""));
    if (!item || item.tests || questionsOf(item).length) return;
    const done = () => el("p", {className: "fh-read"}, badge("Complete"), " You have read this.");
    const box = el("p", {className: "fh-read"}, el("button", {type: "button", textContent: "I have read this", onclick: () => {
      try { localStorage.setItem(`${prefix}${item.slug}/read`, "1"); } catch { return box.append(" Not saved: this browser is blocking storage."); }
      box.replaceWith(done());
      sync().catch(() => {});
    }}));
    document.querySelector(".fh-credit")?.before(here({course, prefix}).now.read.includes(item.slug) ? done() : box);
  };

  const index = /^\/fall26\/(labs|readings)\/?$/.test(location.pathname);
  if (summary || index) (async () => {
    const info = await ready;
    let record = here(info).now, problem = "";
    if (summary) show(info.course, record);
    try { record = await sync(true); }
    catch (err) {
      if (err.status === 401) window.firehoseLoggedOut?.();
      problem = "The server could not be reached. This is what this browser knows. Your progress will be sent later.";
    }
    if (summary) show(info.course, record, problem);
    else mark(info.course, record);
  })().catch(() => { summary?.replaceChildren(el("p", {textContent: "Your progress could not be loaded. Reload the page and try again."})); });
  else {
    offer().catch(() => {});
    sync().catch(() => {});
  }
  document.addEventListener("visibilitychange", () => { if (document.hidden) sync().catch(() => {}); });
})();
