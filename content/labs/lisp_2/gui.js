/* A Scheme REPL, using the code in lab.py. It can evaluate some files first. */
window.firehoseGui = async (root, ask) => {
  root.innerHTML = `<pre class="fr-log" role="log" aria-label="Session" style="height: 18em; overflow: auto; resize: vertical; white-space: pre-wrap; overflow-wrap: anywhere; margin: 0 0 .6em; padding: .6em; background: #f3f4f7; color: #111"></pre>
    <form style="display: flex; flex-wrap: wrap; gap: .5em; align-items: center"><label style="flex: 1 1 14em; display: flex; gap: .4em; align-items: center"><code>in&gt;</code>
    <input data-line style="flex: 1; min-width: 0; font-family: ui-monospace, Consolas, monospace" aria-label="Scheme expression" autocapitalize="none" autocomplete="off" autocorrect="off" spellcheck="false"></label>
    <button>Evaluate</button> <button type="button" data-fresh>Start again</button>
    <label><input type="checkbox" data-verbose> Show tokens and expression</label></form>`;
  const names = ["definitions.scm", "map_filter_reduce.scm", "mice.scm", "sudoku.scm"];
  root.insertAdjacentHTML("afterbegin", `<fieldset style="border: 0; padding: 0; margin: 0 0 .6em"><legend>Files to evaluate first (once <code>evaluate_file</code> works):</legend>
    ${names.map(name => `<label style="margin-right: 1em; white-space: nowrap"><input type="checkbox" value="${name}"> <code>${name}</code></label> `).join("")}</fieldset>`);
  const files = () => [...root.querySelectorAll("fieldset input:checked")].map(box => box.value);
  const log = root.querySelector("pre"), line = root.querySelector("[data-line]"), verbose = root.querySelector("[data-verbose]");
  const old = [];
  let at = 0;
  const write = text => { log.append(text + "\n"); log.scrollTop = log.scrollHeight; };
  const send = request => ask({verbose: verbose.checked, files: files(), ...request}).then(text => { if (text) write(text); }, () => write("  There was a Python error. It is shown below."));
  root.querySelector("form").onsubmit = event => {
    event.preventDefault();
    const text = line.value.trim();
    if (!text) return;
    old.push(text);
    at = old.length;
    line.value = "";
    write("in> " + text);
    send({line: text});
  };
  // The up and down keys bring back earlier lines.
  line.onkeydown = event => {
    const step = {ArrowUp: -1, ArrowDown: 1}[event.key];
    if (!step) return;
    event.preventDefault();
    at = Math.max(0, Math.min(old.length, at + step));
    line.value = old[at] ?? "";
  };
  root.querySelector("[data-fresh]").onclick = () => { log.textContent = ""; send({fresh: true}); };
  root.querySelector("fieldset").onchange = () => { log.textContent = ""; send({fresh: true}); };
  line.focus();
};
