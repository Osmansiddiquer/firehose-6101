/* A page for playing Snekoban with the code in lab.py. */
window.firehoseGui = async (root, ask) => {
  const names = await ask({names: true}).catch(() => []);
  root.innerHTML = `<style>
    .snek td { width: 2.2em; height: 2.2em; padding: 0; text-align: center; border: 1px solid #ddd; font-size: 1.1em; line-height: 1; }
    .snek { border-collapse: collapse; margin: .8em 0; } .snek .wall { background: #6b7280; } .snek .target { background: #ffe08a; }
    .snek-pad button { width: 3.2em; height: 2.6em; } .snek-row { margin: .5em 0; }</style>
    <div class="snek-row"><label>Level <select></select></label> <button data-restart>Restart</button> <button data-undo>Undo</button> <button data-solve>Solve it</button> <button data-next hidden>Next step</button></div>
    <div class="snek-row"><label><input type="checkbox" data-finished> Play the finished game (without your code)</label></div>
    <div data-board></div><div role="status" data-say></div>
    <div class="snek-pad"><button data-move="left" aria-label="left">←</button> <button data-move="up" aria-label="up">↑</button> <button data-move="down" aria-label="down">↓</button> <button data-move="right" aria-label="right">→</button></div>
    <details class="snek-row"><summary>Follow a list of directions</summary><input type="text" size="40" aria-label="List of directions" placeholder='["up", "left", "left"]'> <button data-follow>Use this list</button> Then press <strong>Next step</strong>.</details>
    <details class="snek-row"><summary>Load a board of your own</summary><textarea rows="5" style="width:100%" aria-label="Board as JSON"></textarea><button data-load>Load this board</button></details>`;
  const find = selector => root.querySelector(selector), select = find("select"), say = find("[data-say]"), next = find("[data-next]");
  names.forEach(name => select.append(new Option(name, name)));
  let plan = [], level = null, earlier = [], current = null;

  // The finished game, for boards in the standard form.
  const STEPS = {up: [-1, 0], down: [1, 0], left: [0, -1], right: [0, 1]};
  const won = board => board.flat().some(cell => cell.includes("target")) && board.flat().every(cell => !cell.includes("target") || cell.includes("computer"));
  const step = (board, move) => {
    const next = structuredClone(board), [dr, dc] = STEPS[move];
    const r = next.findIndex(row => row.some(cell => cell.includes("player"))), c = next[r].findIndex(cell => cell.includes("player"));
    const shift = (name, from, to) => { from.splice(from.indexOf(name), 1); to.push(name); };
    const near = next[r + dr][c + dc];
    if (near.includes("wall")) return board;
    if (near.includes("computer")) {
      const far = next[r + 2 * dr][c + 2 * dc];
      if (far.includes("wall") || far.includes("computer")) return board;
      shift("computer", near, far);
    }
    shift("player", next[r][c], near);
    return next;
  };
  const finished = request => {
    if (request.board) { current = request.board; earlier = []; }
    if (request.undo && earlier.length) current = earlier.pop();
    if (request.move) { earlier.push(current); current = step(current, request.move); }
    return {board: current, won: won(current)};
  };

  const draw = view => {
    const table = document.createElement("table");
    table.className = "snek";
    for (const row of view.board) {
      const line = table.insertRow();
      for (const cell of row) {
        const box = line.insertCell();
        box.className = cell.filter(name => name === "wall" || name === "target").join(" ");
        box.textContent = (cell.includes("computer") ? "💻" : "") + (cell.includes("player") ? "🐍" : "");
        box.title = cell.join(", ");
      }
    }
    find("[data-board]").replaceChildren(table);
    say.textContent = view.won ? "You won!" : "";
  };
  const send = async (request, keep) => {
    if (!keep) plan = [];
    try {
      const view = find("[data-finished]").checked ? finished(request) : await ask(request);
      draw(view);
      if (view.solved) {
        plan = view.moves || [];
        say.textContent = view.moves ? `solve_puzzle found ${plan.length} moves: ${plan.join(", ")}` : "solve_puzzle returned None: there is no solution from here.";
      }
    } catch (err) { say.textContent = ""; }
    next.hidden = !plan.length;
  };
  const start = () => send({board: level});
  const choose = async () => { try { level = await ask({raw: select.value}); } catch { return; } await start(); };
  select.onchange = choose;
  find("[data-restart]").onclick = start;
  find("[data-undo]").onclick = () => send({undo: true});
  find("[data-finished]").onchange = event => { find("[data-solve]").disabled = event.target.checked; start(); };
  find("[data-follow]").onclick = () => {
    plan = find("[aria-label='List of directions']").value.match(/up|down|left|right/g) || [];
    say.textContent = plan.length ? `${plan.length} moves are ready.` : "Write directions such as up, left, left.";
    next.hidden = !plan.length;
  };
  find("[data-solve]").onclick = () => send({solve: true});
  next.onclick = () => send({move: plan.shift()}, true);
  find("[data-load]").onclick = () => {
    let board;
    try { board = JSON.parse(find("textarea").value); } catch { say.textContent = "That is not valid JSON. Use double quotes, and no comma after the last item."; return; }
    level = board;
    start();
  };
  root.querySelectorAll("[data-move]").forEach(button => { button.onclick = () => send({move: button.dataset.move}); });
  root.tabIndex = 0;
  root.onkeydown = event => {
    const move = {ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right"}[event.key];
    if (!move || ["TEXTAREA", "SELECT", "INPUT"].includes(event.target.tagName)) return;
    event.preventDefault();
    send({move});
  };
  root.focus({preventScroll: true});
  choose();
};
