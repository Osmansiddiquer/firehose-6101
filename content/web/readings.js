/* Exercises, step-throughs and small widgets on the reading pages. */
(() => {
  "use strict";
  const slug = location.pathname.replace(/\/+$/, "").split("/").pop();
  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };
  const fetchOk = async url => {
    const reply = await fetch(url, {credentials: "same-origin"});
    if (!reply.ok) throw Error("Could not load " + url);
    return reply;
  };
  /* `code` in explanations */
  const prose = text => {
    const p = el("p");
    text.split("`").forEach((part, i) => p.append(i % 2 ? el("code", {textContent: part}) : part));
    return p;
  };

  /* ---- step-throughs ---- */
  const CALLS = [
    ["subsequences([1, 2])", 0], ["subsequences([2])", 1], ["subsequences([])", 2], ["subsequences([])", 2],
    ["subsequences([2])", 1], ["subsequences([])", 2], ["subsequences([])", 2],
  ];
  const NOTES = [
    "The original call. Its result needs the subsequences of [2] twice.",
    "It starts with the call on the left of the |.",
    "That call needs the subsequences of [] twice. Here is the first.",
    "And the second. Now subsequences([2]) can return.",
    "Back at the top, the right side of the | asks for the subsequences of [2] all over again.",
    "None of the earlier work was kept, so this repeats too.",
    "Seven calls in total. Saving rest_seq needed only three.",
  ];
  const buildCallTree = box => CALLS.forEach((_, now) => {
    const list = el("ol", {className: "fh-calls"});
    CALLS.slice(0, now + 1).forEach(([label, depth], i) => {
      const item = el("li", {}, el("code", {textContent: label}));
      item.style.marginLeft = depth * 2.2 + "em";
      if (i === now) item.className = "fh-now";
      if (i >= 4) item.append(" repeated work");
      list.append(item);
    });
    box.append(el("div", {className: "step"}, list, el("p", {textContent: NOTES[now]})));
  });
  const buildFifteen = box => {
    const board = box.dataset.fifteen.split(" ").map(Number), moves = box.dataset.moves.split(" ").map(Number);
    const show = moved => {
      const grid = el("div", {className: "fh-fifteen"});
      board.forEach(tile => grid.append(el("span", {textContent: tile || "", className: !tile ? "fh-gap" : tile === moved ? "fh-now" : ""})));
      box.append(el("div", {className: "step"}, grid, el("p", {textContent: moved ? `Slide tile ${moved}.` : "The starting board."})));
    };
    show(0);
    for (const tile of moves) {
      const from = board.indexOf(tile), gap = board.indexOf(0);
      board[gap] = tile;
      board[from] = 0;
      show(tile);
    }
  };
  document.querySelectorAll("[data-calltree]").forEach(buildCallTree);
  document.querySelectorAll("[data-fifteen]").forEach(buildFifteen);
  document.querySelectorAll(".multistep").forEach(box => {
    const steps = [...box.children].filter(x => x.classList.contains("step"));
    if (steps.length < 2) return;
    let at = 0;
    const button = (label, to) => el("button", {type: "button", textContent: label, onclick: () => show(to())});
    const back = button("← Previous", () => at - 1), next = button("Next →", () => at + 1);
    const first = button("Start over", () => 0);
    const where = el("span", {className: "fh-where"});
    where.setAttribute("aria-live", "polite");
    const show = n => {
      at = Math.max(0, Math.min(steps.length - 1, n));
      steps.forEach((step, i) => { step.hidden = i !== at; });
      steps[at].querySelectorAll("img").forEach(img => { img.loading = "eager"; });
      steps[at + 1]?.querySelectorAll("img").forEach(img => { new Image().src = img.src; });
      back.disabled = first.disabled = at === 0;
      next.disabled = at === steps.length - 1;
      where.textContent = `Step ${at + 1} of ${steps.length}`;
    };
    box.prepend(el("div", {className: "fh-stepper"}, back, next, first, where));
    show(0);
  });

  /* Lines the text calls "highlighted". The line-number plugin runs on load. */
  const highlight = () => document.querySelectorAll("[data-hl]").forEach(box => {
    for (const n of box.dataset.hl.split(" ")) box.querySelectorAll(`[data-line-number="${n}"]`).forEach(x => x.classList.add("fh-hl"));
  });
  // The plugin adds the numbered lines a little after the page loads.
  addEventListener("load", () => { highlight(); setTimeout(highlight, 300); setTimeout(highlight, 1500); });

  /* ---- exercises ---- */
  const boxes = [...document.querySelectorAll("[data-fh-practice]")];
  if (!boxes.length) return;
  const answersReady = fetchOk("/assets/reading-answers.json").then(r => r.json());
  answersReady.catch(() => {});
  const owner = fetchOk("/api/local-config").then(r => r.json()).then(c => c.localStorageKey);
  const keyFor = async qid => `firehose/${await owner}/${slug}/${qid}`;

  const graderFiles = async () => {
    const names = {"meter.py": "/assets/grader/meter.py", "readings.py": "/assets/grader/readings.py"};
    if (slug === "graph_search") names["words.txt"] = "/media/graph_search/words.txt";
    return Object.fromEntries(await Promise.all(Object.entries(names).map(async ([k, url]) => [k, await (await fetchOk(url)).text()])));
  };

  /* Ignore spacing and quote style, but not inside words. */
  const tidy = text => text.replace(/\r/g, "").replace(/"/g, "'").split("\n").map(line =>
    line.trim().replace(/\s+/g, " ").replace(/ ?([\[\](){},:]) ?/g, "$1").replace(/,([)\]}])/g, (m, c) => c === ")" ? m : c)).join("\n").trim();
  /* The order inside a set or a dictionary does not matter, and neither does it in a logic formula
   * (a list of clauses, which are lists of literals like ('a',True)). */
  const FORMULA = /^\[(\[(\('\w+',(True|False)\),?)*\],?)*\]$/;
  const sameText = (a, b) => {
    const plain = text => {
      const flat = tidy(/^\s*[[{]/.test(text) ? text.replace(/\n/g, " ") : text);
      if (/^\{[^{}]*\}$/.test(flat)) return flat.slice(1, -1).split(/,(?![^(]*\))/).sort().join();
      if (FORMULA.test(flat)) return "formula" + (flat.slice(1, -1).match(/\[[^\]]*\]/g) || []).map(clause => (clause.match(/\([^)]*\)/g) || []).sort().join()).sort().join(";");
      return flat;
    };
    return plain(a) === plain(b);
  };

  let schemeReady = null;
  boxes.forEach(box => {
    const qid = box.dataset.fhPractice, key = slug + "/" + qid, kind = box.dataset.fhKind;
    const fields = [...box.querySelectorAll("[data-fh-answer]")];
    const checkButton = box.querySelector("[data-fh-check]"), controls = checkButton.parentNode;
    const status = box.querySelector("[data-fh-status]"), feedback = box.querySelector("[data-fh-feedback]");
    const picked = kind === "radio" || kind === "checkbox";
    const read = () => picked ? fields.filter(x => x.checked).map(x => x.value) : fields[0].value;
    const write = value => picked ? fields.forEach(x => { x.checked = value.includes(x.value); }) : (fields[0].value = value);
    const starter = read();
    let touched = false, solved = false, saving = 0;

    const saveNow = async () => {
      clearTimeout(saving);
      try { localStorage.setItem(await keyFor(qid), JSON.stringify({value: read(), solved})); }
      catch { status.textContent = "Not saved: this browser is blocking storage."; }
    };
    const save = () => { clearTimeout(saving); saving = setTimeout(saveNow, 200); };
    const mark = ok => { box.classList.toggle("fh-right", ok === true); box.classList.toggle("fh-wrong", ok === false); };
    const say = (message, output, ok) => {
      mark(ok);
      feedback.replaceChildren(el("p", {className: "fh-verdict", textContent: message}));
      if (output) feedback.append(el("pre", {className: "fh-output", textContent: output}));
    };
    const viewButton = el("button", {type: "button", textContent: "View answer", hidden: true});
    const answerBox = el("div", {className: "fh-answer", hidden: true});
    controls.insertBefore(viewButton, status);
    box.append(answerBox);
    viewButton.onclick = async () => {
      if (!answerBox.hidden) { answerBox.hidden = true; viewButton.textContent = "View answer"; return; }
      const answer = (await answersReady)[key];
      answerBox.replaceChildren();
      if (answer.solution) answerBox.append(el("pre", {}, el("code", {textContent: answer.solution})));
      else if (answer.answers) answerBox.append(el("pre", {textContent: answer.answers[0]}));
      else {
        const labels = answer.values.map(v => kind === "select" ? [...fields[0].options].find(o => o.value === v).cloneNode(true)
          : fields.find(x => x.value === v).parentNode.querySelector("label").cloneNode(true));
        answerBox.append(el("ul", {}, ...labels.map(l => el("li", {}, ...l.childNodes))));
      }
      answerBox.append(prose(answer.explain));
      answerBox.hidden = false;
      viewButton.textContent = "Hide answer";
    };

    async function submit(onlyRun) {
      const answer = (await answersReady)[key], value = read();
      if (!value.length || (typeof value === "string" && !value.trim())) return say(kind === "checkbox" ? "Choose at least one option." : "Enter an answer first.");
      if (answer.type === "choice" || answer.type === "text") {
        const ok = answer.type === "choice" ? [].concat(value).sort().join() === answer.values.join() : answer.answers.some(a => sameText(a, value));
        solved ||= ok;
        say(ok ? "Correct." : kind === "checkbox" ? "Not quite. Some boxes are wrong or missing." : "Not quite. Try again.", "", ok);
      } else if (answer.type === "scheme") {
        await (schemeReady ||= new Promise((resolve, reject) => document.head.append(el("script", {src: "/assets/scheme.js", onload: resolve, onerror: () => { schemeReady = null; reject(Error("The checker could not be loaded. Try again.")); }}))));
        const wrong = answer.tests ? firehoseScheme.problem(value, answer.tests) : answer.answers.some(a => firehoseScheme.same(a, value)) ? "" : "Not quite. Try again.";
        solved ||= !wrong;
        say(wrong || "Correct.", "", !wrong);
      } else {
        const result = await firehosePython({module: "readings", files: graderFiles,
          request: {key, source: value, only_run: onlyRun}, status: text => { status.textContent = text; }});
        if (onlyRun) say(result.message || (result.output ? "Output:" : "Your code ran and printed nothing."), result.output, result.message ? false : undefined);
        else { solved ||= result.ok; say(result.message, result.output, result.ok); }
      }
      if (!onlyRun) viewButton.hidden = false;
      await saveNow();
    }
    const guard = onlyRun => async () => {
      const buttons = [...controls.querySelectorAll("button")].filter(b => b !== viewButton);
      buttons.forEach(b => { b.disabled = true; });
      try { await submit(onlyRun); }
      catch (err) { say(err.message); }
      finally { status.textContent = ""; buttons.forEach(b => { b.disabled = false; }); }
    };
    checkButton.onclick = guard(false);
    if (kind === "code") {
      controls.insertBefore(el("button", {type: "button", textContent: "Run", onclick: guard(true)}), checkButton);
      controls.insertBefore(el("button", {type: "button", textContent: "Reset", onclick: () => {
        if (confirm("Replace your code with the original starting point?")) { write(starter); mark(); feedback.replaceChildren(); save(); }
      }}), viewButton);
      fields[0].rows = Math.max(8, starter.split("\n").length + 2);
      fields[0].addEventListener("keydown", event => {
        // Tab indents. Escape first, then Tab, leaves the box.
        if (event.key === "Escape") { fields[0].dataset.leave = "1"; return; }
        if (event.key !== "Tab" || event.shiftKey || fields[0].dataset.leave) { delete fields[0].dataset.leave; return; }
        event.preventDefault();
        fields[0].setRangeText("    ", fields[0].selectionStart, fields[0].selectionEnd, "end");
        fields[0].dispatchEvent(new Event("input"));
      });
    } else if (kind === "text") fields[0].addEventListener("keydown", event => { if (event.key === "Enter") checkButton.click(); });
    fields.forEach(field => field.addEventListener("input", () => { touched = true; mark(); feedback.replaceChildren(); save(); }));
    keyFor(qid).then(name => {
      const saved = JSON.parse(localStorage.getItem(name) || "null");
      if (!saved || touched) return;
      write(saved.value);
      solved = saved.solved;
      if (solved) { say("Solved earlier.", "", true); viewButton.hidden = false; }
    }).catch(() => {});
  });
})();
