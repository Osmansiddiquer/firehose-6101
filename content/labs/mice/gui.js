/* A page for playing Mice-sleeper with the code in lab.py. */
window.firehoseGui = async (root, ask) => {
  root.innerHTML = `<style>
    .mice-board { border-collapse: collapse; } .mice-board td { padding: 0; }
    .mice-board button { width: 2em; height: 2em; padding: 0; border: 1px solid #b8bfcc; border-radius: 0; background: #fff; line-height: 1; font-weight: bold; }
    .mice-board button.hidden { background: #c9d6ea; } .mice-all { display: flex; flex-wrap: wrap; gap: 1em; margin: .8em 0; } .mice-row { margin: .5em 0; }
    .mice-row input[type=text], .mice-row input[type=number] { width: 7em; }</style>
    <div class="mice-row"><label>Dimensions <input type="text" value="8, 10" data-dims></label> <label>Mice <input type="number" min="0" value="10" data-mice></label> <label>Seed <input type="number" min="1" placeholder="none" data-seed></label> <button data-new>New game</button></div>
    <div class="mice-row"><label><input type="checkbox" data-bed> Put beds instead of revealing</label> <label><input type="checkbox" data-all> Show all cells</label></div>
    <div role="status" data-say></div><div class="mice-all" data-boards></div>
    <details><summary>This game as Python code</summary><pre><code data-log></code></pre></details>`;
  const find = selector => root.querySelector(selector), say = find("[data-say]");
  const colors = {1: "#1d4ed8", 2: "#15803d", 3: "#b91c1c", 4: "#6b21a8"};
  const send = async request => {
    let view;
    try { view = await ask({...request, all: find("[data-all]").checked}); } catch { return; }
    if (request.new) find("[data-log]").textContent = "";
    find("[data-log]").textContent += view.code.map(line => line + "\n").join("");
    const boards = [];
    const walk = (part, place) => {
      if (Array.isArray(part[0]) && Array.isArray(part[0][0])) return part.forEach((inner, i) => walk(inner, [...place, i]));
      const flat = !Array.isArray(part[0]);
      const box = document.createElement("div"), table = box.appendChild(document.createElement("table"));
      if (place.length) box.prepend(`(${[...place, "row", "col"].join(", ")})`);
      table.className = "mice-board";
      (flat ? [part] : part).forEach((cells, row) => {
        const line = table.insertRow();
        cells.forEach((cell, col) => {
          const button = line.insertCell().appendChild(document.createElement("button")), where = flat ? [col] : [...place, row, col];
          button.textContent = {m: "🐭", B: "🛏️", _: ""}[cell] ?? cell;
          button.className = cell === "_" || cell === "B" ? "hidden" : "";
          button.style.color = colors[cell] || "#111";
          button.setAttribute("aria-label", `${where.join(", ")}: ${cell === "_" ? "hidden" : cell === " " ? "empty" : cell}`);
          button.onclick = () => send({[find("[data-bed]").checked ? "bed" : "reveal"]: where});
          button.oncontextmenu = event => { event.preventDefault(); send({bed: where}); };
        });
      });
      boards.push(box);
    };
    walk(view.board, []);
    find("[data-boards]").replaceChildren(...boards);
    say.textContent = [view.message, {won: "You won! Everybody is still asleep.", lost: "Oh no, you woke up a mouse."}[view.state]].filter(Boolean).join(". ");
  };
  const start = () => {
    const dims = find("[data-dims]").value.split(/[^0-9]+/).filter(Boolean).map(Number), mice = Number(find("[data-mice]").value);
    const cells = dims.reduce((a, b) => a * b, 1);
    if (!dims.length || !cells || cells > 2500) { say.textContent = "Write the dimensions like this: 8, 10 or 5, 5, 3. The board may have at most 2500 cells."; return; }
    if (mice > cells - 3 ** dims.length) { say.textContent = "That is too many mice for this board. There has to be room for a safe first move."; return; }
    send({new: [dims, mice, Number(find("[data-seed]").value) || null]});
  };
  find("[data-new]").onclick = start;
  find("[data-all]").onchange = () => send({});
  start();
};
