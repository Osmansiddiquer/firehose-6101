/* A page for exploring the film databases with the code in lab.py. */
window.firehoseGui = async (root, ask) => {
  root.innerHTML = `<style>
    .bacon-row { margin: .7em 0; } .bacon-row label { display: inline-block; margin: 0 .8em .4em 0; } .bacon-row input { max-width: 100%; box-sizing: border-box; }
    .bacon-path { display: flex; flex-wrap: wrap; align-items: center; list-style: none; margin: .8em 0; padding: 0; }
    .bacon-path li { display: flex; align-items: center; margin: .3em 0; } .bacon-path li + li::before { content: ""; width: 2em; border-top: 2px solid #6b7280; }
    .bacon-path span { border: 2px solid #6b7280; border-radius: 1.2em; padding: .3em .8em; background: #fff; color: #111; } .bacon-path li:first-child span, .bacon-path li:last-child span { background: #ffe08a; }</style>
    <div class="bacon-row"><label>Database <select><option>small</option><option>large</option></select></label></div>
    <div class="bacon-row"><label>First actor <input data-first list="bacon-names" value="Kevin Bacon"></label> <label>Second actor <input data-second list="bacon-names"></label><datalist id="bacon-names"></datalist><br>
      <button data-ask="together">Acted together?</button> <button data-ask="path">Find a path</button> <button data-ask="bacon">Bacon path to the second actor</button></div>
    <div class="bacon-row"><label>Bacon number <input data-number type="number" min="0" value="1" style="width: 5em"></label> <button data-count>Who has this number?</button></div>
    <div role="status" data-say></div><ol class="bacon-path" data-path></ol>`;
  const find = selector => root.querySelector(selector), say = find("[data-say]"), path = find("[data-path]");
  const send = async request => {
    path.replaceChildren();
    say.textContent = "Running your code…";
    try { return await ask({database: find("select").value, ...request}); } catch { say.textContent = ""; }
  };
  const start = async () => {
    const names = await send({names: true});
    if (!names) return;
    find("datalist").replaceChildren(...names.map(name => new Option("", name)));
    find("[data-second]").value = names[0] === "Kevin Bacon" ? names[1] : names[0];
    say.textContent = `${names.length} actors. Type part of a name to see suggestions.`;
  };
  find("select").onchange = start;
  root.querySelectorAll("[data-ask]").forEach(button => { button.onclick = async () => {
    const first = find("[data-first]").value.trim(), second = find("[data-second]").value.trim();
    const view = await send({ask: button.dataset.ask, actors: [first, second]});
    if (!view) return;
    if (view.unknown !== undefined) say.textContent = `There is nobody named "${view.unknown}" in the names database.`;
    else if ("together" in view) say.textContent = view.together ? `Yes, ${first} and ${second} acted together.` : `No, ${first} and ${second} never acted together.`;
    else if (!view.path) say.textContent = "Your function returned None: there is no path.";
    else {
      say.textContent = `Your path has ${view.path.length} actors. A line means that two actors were in a film together.`;
      path.append(...view.path.map(name => { const item = document.createElement("li"), box = document.createElement("span"); box.textContent = name; item.append(box); return item; }));
    }
  }; });
  find("[data-count]").onclick = async () => {
    const number = Number(find("[data-number]").value), view = await send({number});
    if (view) say.textContent = `${view.people.length} actors have the Bacon number ${number}${view.people.length ? ": " : "."}${view.people.slice(0, 40).join(", ")}${view.people.length > 40 ? ", and more." : ""}`;
  };
  start();
};
