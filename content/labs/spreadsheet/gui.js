/* A small spreadsheet, using the code in lab.py. */
window.firehoseGui = async (root, ask) => {
  const columns = [..."ABCDEFGHIJ"], rows = [...Array(16).keys()], cells = {};
  root.innerHTML = `<style>.fs-scroll { overflow: auto; max-height: 34em; } .fs-sheet { border-collapse: collapse; } .fs-sheet th { background: #eef1f6; padding: .2em .5em; position: sticky; top: 0; }
    .fs-sheet td, .fs-sheet th { border: 1px solid #c3c9d4; } .fs-sheet td { padding: 0; min-width: 7em; } .fs-sheet output { display: block; height: 1.5em; padding: 0 .3em; background: #f3f4f7; color: #333; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; max-width: 9em; }
    .fs-sheet input { border: 0; width: 100%; min-width: 7em; box-sizing: border-box; padding: .25em .3em; font: inherit; background: #fff; color: #000; }</style>
    <p>Write a formula in a white field and press Enter. The value appears above it. <span role="status" data-say></span></p>
    <div class="fs-scroll"><table class="fs-sheet"><tr><th></th>${columns.map(c => `<th>${c}</th>`).join("")}</tr>
    ${rows.map(r => `<tr><th>${r}</th>${columns.map(c => `<td><output data-value="${c}${r}"></output><input data-cell="${c}${r}" aria-label="Formula of ${c}${r}" autocapitalize="none" autocomplete="off" spellcheck="false"></td>`).join("")}</tr>`).join("")}</table></div>`;
  const say = root.querySelector("[data-say]");
  let waiting = Promise.resolve();
  const send = async request => {
    say.textContent = "Working…";
    const values = await ask({cells: {...cells}, ...request}).catch(() => null);
    say.textContent = values ? "" : `There was a problem with ${request.name || "the spreadsheet"}.`;
    if (!values) return false;
    root.querySelectorAll("[data-value]").forEach(field => { field.textContent = field.title = values[field.dataset.value] ?? ""; });
    return true;
  };
  root.querySelectorAll("[data-cell]").forEach(field => {
    field.onchange = () => {
      const name = field.dataset.cell, formula = field.value.trim();
      waiting = waiting.then(() => send({name, formula})).then(fine => {
        if (!fine) return;
        delete cells[name];
        if (formula) cells[name] = formula;
      });
    };
  });
  await send({});
};
