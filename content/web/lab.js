/* The lab workspace: editor, tests, pictures and saved results. */
(() => {
  "use strict";
  const root = document.querySelector("[data-lab]");
  if (!root) return;
  const slug = root.dataset.lab, find = name => root.querySelector(`[data-lab-${name}]`);
  const area = root.querySelector("textarea"), paint = root.querySelector(".lab-editor pre"), code = paint.querySelector("code");
  const results = find("results"), status = find("status"), saved = find("saved"), part = find("part");
  const starter = area.value;
  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };

  /* ---- editor ---- */
  const draw = () => {
    const text = area.value + "\n";
    code.innerHTML = window.hljs ? hljs.highlight("python", text).value : "";
    if (!window.hljs) code.textContent = text;
    root.style.setProperty("--lab-digits", String(text.split("\n").length).length);
    code.dataset.lines = text.split("\n").slice(0, -1).map((_, i) => i + 1).join("\n");
  };
  const key = fetch("/api/local-config").then(r => r.json()).then(c => `firehose/${c.localStorageKey}/${slug}/lab.py`);
  let timer = 0, touched = false;
  const store = async () => {
    try { localStorage.setItem(await key, area.value); saved.textContent = "Saved in this browser"; }
    catch { saved.textContent = "Not saved: this browser is blocking storage. Download your file."; }
  };
  const changed = () => {
    touched = true;
    draw();
    saved.textContent = "";
    clearTimeout(timer);
    timer = setTimeout(store, 400);
  };
  const set = text => { area.value = text; changed(); };
  // execCommand keeps the browser's undo history.
  const type = text => { if (!document.execCommand("insertText", false, text)) { area.setRangeText(text, area.selectionStart, area.selectionEnd, "end"); changed(); } };
  let leaving = false;
  area.addEventListener("input", changed);
  area.addEventListener("scroll", () => { paint.scrollTop = area.scrollTop; paint.scrollLeft = area.scrollLeft; });
  area.addEventListener("keydown", event => {
    if (event.key === "Escape") { leaving = true; return; }
    const start = area.value.lastIndexOf("\n", area.selectionStart - 1) + 1;
    if (event.key === "Tab" && !leaving) {
      event.preventDefault();
      const block = area.value.slice(start, area.selectionEnd);
      if (event.shiftKey || block.includes("\n")) {
        const fresh = event.shiftKey ? block.replace(/^ {1,4}/gm, "") : block.replace(/^(?=.)/gm, "    ");
        area.setSelectionRange(start, area.selectionEnd);
        type(fresh);
        area.setSelectionRange(block.includes("\n") ? start : start + fresh.length, start + fresh.length);
      } else type(" ".repeat(4 - (area.selectionStart - start) % 4));
    } else if (event.key === "Enter" && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      const line = area.value.slice(start, area.selectionStart);
      type("\n" + /^ */.exec(line)[0] + (/:\s*(#.*)?$/.test(line) ? "    " : ""));
    } else if (event.key === "Enter") find("test").click();
    if (!["Shift", "Tab"].includes(event.key)) leaving = false;
  });
  area.addEventListener("blur", () => { leaving = false; });
  key.then(name => {
    const old = localStorage.getItem(name);
    if (old !== null && !touched) { area.value = old; draw(); saved.textContent = "Restored from this browser"; }
  }).catch(() => {});
  draw();

  const save = (name, text) => {
    const url = URL.createObjectURL(new Blob([text], {type: "text/plain"}));
    el("a", {href: url, download: name}).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  find("download").onclick = () => save("lab.py", area.value);
  find("upload").onchange = async ({target}) => {
    const file = target.files[0];
    if (file && (area.value === starter || confirm("Replace the code in the editor with this file?"))) set(await file.text());
    target.value = "";
  };
  find("reset").onclick = () => { if (confirm("Replace your code with the original starter file?")) set(starter); };

  // Some labs continue an earlier one: put that code where the starter file asks for it.
  const bring = root.querySelector("[data-lab-import]");
  if (bring) bring.onclick = async () => {
    const from = bring.dataset.labImport, marker = /^# >>> .*\n/m;
    const old = await key.then(k => localStorage.getItem(k.replace(`/${slug}/`, `/${from}/`))).catch(() => null);
    if (!old) return alert("No code from the earlier lab was found in this browser. If you have the file, open it, copy the code, and paste it here.");
    if (!marker.test(area.value)) return alert("Your earlier code seems to be here already. To start over, press Reset first.");
    const code = old.split(/^if __name__ ==/m)[0].trimEnd() + "\n";
    set(area.value.replace(marker, () => code));
  };

  /* ---- a second file, if the lab has one ---- */
  const second = root.querySelector("[data-second-file]"), more = second?.querySelector("textarea");
  // What Python needs for every request: the code, and the second file.
  const student = () => ({source: area.value, ...(second && {extra: {[second.dataset.secondFile]: more.value}})});
  if (second) {
    const path = second.dataset.secondFile, short = path.split("/").pop(), first = more.value, say = second.querySelector("[role=status]");
    const place = key.then(k => k.replace("lab.py", short));
    let edited = false;
    const keep = async () => {
      edited = true;
      try { localStorage.setItem(await place, more.value); say.textContent = "Saved in this browser"; }
      catch { say.textContent = "Not saved: this browser is blocking storage. Download your file."; }
    };
    const replace = text => { more.value = text; keep(); };
    more.addEventListener("input", keep);
    place.then(name => {
      const old = localStorage.getItem(name);
      if (old !== null && !edited) { more.value = old; say.textContent = "Restored from this browser"; }
    }).catch(() => {});
    second.querySelector("[data-second-download]").onclick = () => save(short, more.value);
    second.querySelector("[data-second-upload]").onchange = async ({target}) => {
      const file = target.files[0];
      if (file && (more.value === first || confirm(`Replace the text of ${short} with this file?`))) replace(await file.text());
      target.value = "";
    };
    second.querySelector("[data-second-reset]").onclick = () => { if (confirm(`Replace your ${short} with the original?`)) replace(first); };
  }

  /* ---- running ---- */
  let texts = null;
  const files = () => texts ||= (async () => {
    const reply = await fetch(`/lab-files/${slug}.json`).catch(() => null);
    const all = reply?.ok && await reply.json().catch(() => null);
    if (!all) throw Error("The tests could not be loaded. Reload the page and try again.");
    for (const name in all) if (/\.(png|pickle)$/.test(name)) all[name] = Uint8Array.from(atob(all[name]), c => c.charCodeAt(0)).buffer;
    return all;
  })().catch(err => { texts = null; throw err; });
  // Test names are read from cases.py, so parts can be chosen before running.
  const names = files().then(f => [...f["cases.py"].matchAll(/^@test\("([^"]+)", "([^"]+)"/gm)].map(m => ({part: m[1], name: `${m[1]}: ${m[2]}`})));
  names.then(list => new Set(list.map(t => t.part)).forEach(p => part.append(el("option", {value: p, textContent: p})))).catch(() => {});

  const row = test => {
    const good = test.outcome === "passed";
    const line = el(good ? "div" : "details", {className: "lab-test " + (good ? "lab-pass" : "lab-fail"), open: true});
    line.append(el(good ? "div" : "summary", {}, el("b", {textContent: good ? "Passed" : "Failed"}), " " + test.name.slice(test.part.length + 2)));
    if (!good) {
      line.append(el("pre", {textContent: test.message}));
      if (test.output) line.append(el("p", {textContent: "Your code printed:"}), el("pre", {textContent: test.output}));
    }
    return line;
  };
  const sha = async text => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map(b => b.toString(16).padStart(2, "0")).join("");
  const summary = (done, total, seconds) => {
    const passed = done.filter(t => t.outcome === "passed").length;
    const box = el("div", {className: "lab-summary"}, el("strong", {textContent: `${passed} of ${total} tests passed`}));
    if (total !== done.length) return box;
    const save = el("button", {type: "button", textContent: "Save to Progress"}), note = el("span", {});
    save.onclick = async () => {
      save.disabled = true;
      const failed = done.length - passed;
      const reply = await fetch("/api/runs", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({
        version: 1, lab: slug, python: "3 (browser)", suite_sha256: await sha((await files())["cases.py"]), exit_code: failed ? 1 : 0,
        collection_errors: 0, deselected: (await names).length - done.length, duration_ms: seconds,
        counts: {passed, failed, skipped: 0, xfailed: 0, error: 0}, tests: done.map(t => ({name: t.name, outcome: t.outcome, ms: 0})), profile: []})}).catch(() => null);
      note.textContent = reply?.ok ? " Saved." : " " + ((await reply?.json().catch(() => null))?.error || "Could not save. Try again.");
      save.disabled = Boolean(reply?.ok);
      if (reply?.status === 401) window.firehoseLoggedOut?.();
    };
    box.append(" ", save, note);
    return box;
  };

  let control = null;
  const running = on => {
    for (const name of ["test", "run", "reset", "part"]) find(name).disabled = on;
    find("stop").hidden = !on;
    if (!on) status.textContent = "";
  };
  const python = (request, progress) => {
    control = new AbortController();
    return firehosePython({module: "labs", files, request, progress, signal: control.signal, status: text => { status.textContent = text; }});
  };
  const note = (message, output) => {
    results.append(el("p", {className: "fh-verdict", textContent: message}));
    if (output) results.append(el("pre", {className: "fh-output", textContent: output}));
  };
  async function runTests() {
    let left = (await names).filter(t => !part.value || t.part === part.value);
    const total = left.length, done = [], began = performance.now(), groups = new Map(), code = student();
    results.replaceChildren(el("div", {className: "lab-summary", textContent: `Running ${total} tests…`}));
    const add = test => {
      done.push(test);
      left = left.filter(t => t.name !== test.name);
      if (!groups.has(test.part)) {
        groups.set(test.part, el("section", {}, el("h4", {textContent: test.part})));
        results.append(groups.get(test.part));
      }
      groups.get(test.part).append(row(test));
      results.firstChild.replaceWith(summary(done, total, 0));
    };
    while (left.length) {
      let current = null;
      try {
        const reply = await python({...code, names: left.map(t => t.name)}, step => {
          if (step.starting) { current = step.starting; status.textContent = `Running test ${done.length + 1} of ${total}…`; }
          if (step.test) add(step.test);
        });
        if (reply.message) { results.replaceChildren(); return note(reply.message, reply.output); }
        break;
      } catch (err) {
        // A test that got stuck or broke Python is reported, and the rest carry on in a fresh Python.
        const stuck = err.testFailed && left.find(t => t.name === current);
        if (!stuck) return note(err.message);
        add({...stuck, outcome: "failed", message: err.message, output: ""});
      }
    }
    results.firstChild.replaceWith(summary(done, total, Math.round(performance.now() - began)));
    // The Progress page shows the best run.
    const passed = done.filter(t => t.outcome === "passed").length, place = (await key).replace("lab.py", "tests");
    try { if (passed > Number(localStorage.getItem(place))) localStorage.setItem(place, passed); } catch { /* storage is blocked */ }
  }
  async function runFile() {
    results.replaceChildren();
    const pictures = el("div", {className: "lab-pictures"});
    const reply = await python({...student(), only_run: true}, ({picture, label}) =>
      pictures.append(el("figure", {}, el("img", {src: "data:image/png;base64," + picture, alt: label}), el("figcaption", {}, label + " ", el("a", {href: "data:image/png;base64," + picture, download: label.replace(/\W+/g, "_") + ".png", textContent: "Download"})))));
    if (reply.message) note(reply.message, reply.output);
    else note(reply.output ? "Output:" : pictures.children.length ? "Pictures:" : "Your code ran and printed nothing.", reply.output);
    results.append(pictures);
  }
  const start = job => async () => {
    running(true);
    try { await job(); } catch (err) { note(err.message); } finally { running(false); }
  };
  find("test").onclick = start(runTests);
  find("run").onclick = start(runFile);
  find("stop").onclick = () => control?.abort();
  /* ---- trying the code in a small page of its own (gui.js) ---- */
  const gui = document.querySelector("[data-lab-gui]");
  if (gui) gui.querySelector("button").onclick = async ({target}) => {
    const say = gui.querySelector("span"), problem = gui.querySelector("pre");
    target.disabled = true;
    say.textContent = "Loading…";
    if (!window.firehoseGui) await new Promise((resolve, reject) => document.head.append(el("script", {src: `/lab-files/${slug}/gui.js`, onload: resolve, onerror: reject}))).catch(() => {});
    target.hidden = true;
    let last = Promise.resolve();
    const ask = request => last = last.catch(() => {}).then(async () => {
      const show = text => { problem.textContent = text; problem.hidden = !text; };
      try {
        const reply = await firehosePython({module: "labs", files, request: {...student(), gui: request}, status: text => { say.textContent = text; }});
        show([reply.message, reply.output && "Your code printed:\n" + reply.output].filter(Boolean).join("\n\n"));
        if (reply.message) throw Error(reply.message);
        return reply.view;
      } catch (err) {
        if (problem.hidden) show(err.message);
        throw err;
      } finally {
        say.textContent = "";
      }
    });
    if (window.firehoseGui) firehoseGui(gui.querySelector("div"), ask);
    else say.textContent = "This could not be loaded. Reload the page and try again.";
  };

  /* ---- picture checks: compare a hash of the pixels ---- */
  document.querySelectorAll("[data-picture-check]").forEach(box => {
    const verdict = box.querySelector(".fh-verdict"), name = key.then(k => k.replace("lab.py", box.dataset.pictureCheck));
    const say = (text, ok) => {
      verdict.textContent = text;
      box.classList.toggle("fh-right", ok);
      box.classList.toggle("fh-wrong", !ok);
    };
    name.then(k => { if (localStorage.getItem(k)) say("Solved earlier.", true); }).catch(() => {});
    box.querySelector("input").onchange = async ({target}) => {
      const file = target.files[0];
      target.value = "";
      if (!file) return;
      const image = await createImageBitmap(file, {colorSpaceConversion: "none"}).catch(() => null);
      if (!image) return say("That file could not be read as a picture.", false);
      const width = Number(box.dataset.width), height = Number(box.dataset.height);
      if (image.width !== width || image.height !== height) return say(`Your picture is ${image.width} by ${image.height} pixels. It should be ${width} by ${height}. Did you use the right file?`, false);
      const context = el("canvas", {width, height}).getContext("2d");
      context.drawImage(image, 0, 0);
      const {data} = context.getImageData(0, 0, width, height);
      const ok = await sha([...Array(width * height).keys()].flatMap(i => "color" in box.dataset ? [data[4 * i], data[4 * i + 1], data[4 * i + 2]] : [data[4 * i]]).join(",")) === box.dataset.sha;
      say(ok ? "Correct." : "Not quite. The size is right, but some pixels are wrong.", ok);
      if (ok) try { localStorage.setItem(await name, "1"); } catch { /* storage is blocked */ }
    };
  });

  // Links in the write-up such as <a href="#workspace" data-run-part="Part 2">.
  document.querySelectorAll("[data-run-part]").forEach(link => link.addEventListener("click", () => { part.value = link.dataset.runPart; }));
})();
