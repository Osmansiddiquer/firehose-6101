/* A page that gives students a room, using the code in lab.py. */
window.firehoseGui = async (root, ask) => {
  const problems = await ask({names: true});
  root.innerHTML = `<style>.sat-rooms { display: flex; flex-wrap: wrap; gap: .8em; margin: .8em 0; } .sat-rooms section { border: 1px solid #b8bfcc; border-radius: 6px; padding: .5em .8em; min-width: 9em; }
    .sat-rooms p { margin: .2em 0; } .sat-full { color: #a41621; }</style>
    <label>Problem <select></select></label> <button data-solve>Give everybody a room</button><div role="status" data-say style="margin:.8em 0"></div>
    <div class="sat-rooms" data-rooms></div><details open><summary>Who accepts which rooms?</summary><div data-wishes></div></details>`;
  const find = selector => root.querySelector(selector), select = find("select"), say = find("[data-say]");
  Object.keys(problems).forEach(name => select.append(new Option(name, name)));
  const line = text => Object.assign(document.createElement("p"), {textContent: text});
  const draw = placed => {
    const {students, rooms} = problems[select.value];
    find("[data-rooms]").replaceChildren(...Object.entries(rooms).map(([room, size]) => {
      const box = document.createElement("section"), inside = placed.filter(([, where]) => where === room), title = line(`${room} (${inside.length} of ${size})`);
      title.style.fontWeight = "bold";
      if (inside.length > size) title.className = "sat-full";
      box.append(title, ...inside.map(([name]) => {
        const item = line(name);
        if (!students[name]?.includes(room)) { item.className = "sat-full"; item.textContent += " (does not accept it)"; }
        return item;
      }));
      return box;
    }));
    find("[data-wishes]").replaceChildren(...Object.entries(students).map(([name, wanted]) => line(`${name}: ${wanted.join(", ")}`)));
  };
  select.onchange = () => { say.textContent = ""; draw([]); };
  find("[data-solve]").onclick = async () => {
    say.textContent = "Working…";
    const {students, rooms} = problems[select.value];
    const view = await ask({students, rooms}).catch(() => null);
    if (!view) { say.textContent = ""; return; }
    draw(view.found || []);
    say.textContent = `Your formula has ${view.clauses} clauses. ` + (view.possible ? `${new Set((view.found || []).map(([name]) => name)).size} of ${Object.keys(students).length} students got a room.` : "satisfying_assignment returned None: there is no way to do it.");
  };
  draw([]);
};
