/* Drives the real site in Chromium: npm run test:browser. Set SHOTS=dir to keep screenshots.
 * Answers every reading exercise with its reference answer, and a few with bad ones. */
import {spawn} from "node:child_process";
import {existsSync, readFileSync} from "node:fs";
import {createRequire} from "node:module";
import assert from "node:assert/strict";

const {chromium} = createRequire(import.meta.url)("playwright");
const answers = JSON.parse(readFileSync(new URL("../content/answers.json", import.meta.url)));
const port = 3917, site = `http://localhost:${port}`, shots = process.env.SHOTS;
const server = spawn(process.execPath, ["scripts/dev.mjs"], {env: {...process.env, PORT: port}});
await new Promise(resolve => server.stdout.once("data", resolve));
const proxy = process.env.HTTPS_PROXY;
const browser = await chromium.launch(proxy ? {proxy: {server: proxy, bypass: "localhost"}} : {});
try {
  const context = await browser.newContext({viewport: {width: 1100, height: 900}});
  const problems = [];
  const open = async () => {
    const tab = await context.newPage();
    tab.on("pageerror", e => problems.push(e.message));
    return tab;
  };
  const page = await open();
  await page.goto(site + "/fall26/readings/recursion2");
  await page.fill("input[name=code]", "local-development-code");
  await page.click("button");
  const verdict = async (box, press = "[data-fh-check]") => {
    await box.locator(press).click();
    await box.locator(".fh-verdict").waitFor({timeout: 120000});
    return box.locator(".fh-verdict").innerText();
  };
  const slugs = [...new Set(Object.keys(answers).map(k => k.split("/")[0]))];
  const checkReading = async (page, slug) => {
    const isLab = existsSync(new URL(`../content/labs/${slug}`, import.meta.url));
    await page.goto(`${site}/fall26/${isLab ? "labs" : "readings"}/${slug}`);
    for (const [key, a] of Object.entries(answers).filter(([k]) => k.startsWith(slug + "/"))) {
      const box = page.locator(`[data-fh-practice="${key.split("/")[1]}"]`);
      await box.evaluate(node => { for (let p = node.parentElement; p; p = p.parentElement) if (p.tagName === "DETAILS") p.open = true; });
      const kind = await box.getAttribute("data-fh-kind");
      if (kind === "select") await box.locator("select").selectOption(a.values[0]);
      else if (a.values) for (const v of a.values) await box.locator(`input[value="${v}"]`).check();
      else await box.locator("[data-fh-answer]").fill(a.solution || a.answers[0]);
      assert.equal(await verdict(box), "Correct.", key);
      await box.getByText("View answer").click();
      assert.ok((await box.locator(".fh-answer").innerText()).length > 10, key);
    }
    const bad = await page.$$eval(".cs_page_body img", async list => {
      list.forEach(i => { i.loading = "eager"; });
      await Promise.all(list.map(i => i.decode().catch(() => {})));
      return list.filter(i => !i.naturalWidth).map(i => i.src);
    });
    assert.deepEqual(bad, [], slug);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, slug + " scrolls sideways");
    console.log("ok", slug);
  };
  // Four tabs share the list of readings.
  await Promise.all([1, 2, 3, 4].map(async () => {
    const tab = await open();
    while (slugs.length) await checkReading(tab, slugs.shift());
    await tab.close();
  }));
  await page.goto(site + "/fall26/readings/recursion2");
  const depth = page.locator('[data-fh-practice="tree_depth"]');
  await page.waitForFunction(() => document.querySelector("#fh_tree_depth").value.includes("default=0"));
  await depth.locator("textarea").fill("def tree_depth(t):\n    if not children(t): return 1\n    best = 0\n    for c in children(t):\n        if tree_depth(c) > best: best = tree_depth(c)\n    return best + 1");
  assert.match(await verdict(depth), /too slow/);
  if (shots) await depth.screenshot({path: shots + "/slow.png"});
  const sum = page.locator('[data-fh-practice="tree_sum"]');
  for (const [code, want] of [["def tree_sum(t):\n    return tree_sum(t)", /RecursionError/], ["def tree_sum(t):\n    while True: pass", /work limit/]]) {
    await sum.locator("textarea").fill(code);
    assert.match(await verdict(sum), want);
  }
  await sum.locator("textarea").fill("print('hi')");
  await sum.getByRole("button", {name: "Run"}).click();
  await sum.locator(".fh-output").waitFor();
  assert.match(await sum.locator(".fh-output").innerText(), /hi/);
  console.log("ok feedback");
  // A wrong choice gets a plain message and a way to see why.
  await page.goto(site + "/fall26/readings/flood_fill");
  const zip = page.locator('[data-fh-practice="zip1"]');
  await page.waitForFunction(() => document.querySelector("#fh_zip1_1").checked);
  await zip.locator('input[value="2"]').check();
  assert.equal(await verdict(zip), "Not quite. Try again.");
  await zip.getByText("View answer").click();
  assert.match(await zip.locator(".fh-answer").innerText(), /stops as soon as any input runs out/);
  if (shots) await zip.screenshot({path: shots + "/zip.png"});
  if (shots) for (const [slug, sel] of [["recursion", "[data-calltree]"], ["graph_search", "#solution_fifteen"], ["functions", ".multistep"], ["inheritance", "#code-example-b1"], ["recursion2", ".fh-displaymath"], ["backtracking", ".fh-figure"]]) {
    await page.goto(`${site}/fall26/readings/${slug}`, {waitUntil: "load"});
    const spot = page.locator(sel).first();
    if (sel !== "#code-example-b1" && await spot.getByText("Next →").count()) { await spot.getByText("Next →").click(); await spot.getByText("Next →").click(); }
    await spot.scrollIntoViewIfNeeded();
    await page.waitForTimeout(500);
    await page.screenshot({path: `${shots}/${slug}.png`});
  }
  await page.goto(site + "/fall26/readings/inheritance");
  await page.locator("#code-example-b1 .fh-hl").first().waitFor();
  // Labs: a stuck test is stopped and the rest still run; finished code passes.
  const lab = "image_processing", editor = page.locator(".lab-editor textarea");
  await page.goto(`${site}/fall26/labs/${lab}`);
  await page.waitForFunction(() => document.querySelectorAll("[data-lab-part] option").length > 1);
  const starter = await editor.inputValue();
  const finish = () => page.waitForFunction(() => /tests passed/.test(document.querySelector(".lab-summary")?.textContent) && document.querySelector("[data-lab-stop]").hidden, null, {timeout: 120000});
  const summary = () => page.locator(".lab-summary strong").innerText();
  await editor.fill(starter.replace('return image["pixels"][row * image["height"] + col]', "while True: pass"));
  await page.selectOption("[data-lab-part]", "Part 1");
  await page.click("[data-lab-test]");
  await page.locator("[data-lab-stop]").waitFor();
  await page.waitForFunction(() => /Running test/.test(document.querySelector("[data-lab-status]").textContent), null, {timeout: 60000});
  await page.click("[data-lab-stop]");
  await page.getByText("Stopped.", {exact: true}).waitFor();
  await editor.fill(starter);
  await page.click("[data-lab-test]");
  await finish();
  assert.match(await summary(), /^[0-2] of 8 tests passed$/);
  if (shots) await page.locator("#workspace").screenshot({path: shots + "/lab-fail.png"});
  await page.click("[data-lab-run]");
  await page.locator(".lab-pictures img").waitFor();
  await page.waitForTimeout(600);
  await page.reload();
  assert.equal(await editor.inputValue(), starter);
  await editor.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.type("def f():\nreturn 1");
  assert.ok((await editor.inputValue()).endsWith("def f():\n    return 1"), "Enter keeps the indentation");
  if (process.env.LAB_SOLUTIONS) {
    await editor.fill(readFileSync(`${process.env.LAB_SOLUTIONS}/${lab}.py`, "utf8"));
    await page.selectOption("[data-lab-part]", "");
    await page.click("[data-lab-test]");
    await finish();
    const [passed, total] = (await summary()).match(/\d+/g);
    assert.equal(passed, total);
    // Check the report against the real validator, too.
    const [request] = await Promise.all([page.waitForRequest("**/api/runs"), page.getByRole("button", {name: "Save to Progress"}).click()]);
    const {validatedReport} = await import("../lib/app.mjs");
    assert.ok(validatedReport(request.postDataJSON(), lab), "the saved report is valid");
    await page.click("[data-lab-run]");
    await page.waitForFunction(() => document.querySelectorAll(".lab-pictures img").length === 3, null, {timeout: 60000});
    if (shots) await page.locator("#workspace").screenshot({path: shots + "/lab-pass.png"});
    // Picture checks accept a picture downloaded from the page, and nothing else.
    const code = await editor.inputValue();
    await editor.fill(code + '    fern = load_image("images/fern.png")\n    show(inverted(fern), "one")\n    show(blurred(fern, 13), "two")\n');
    await page.click("[data-lab-run]");
    await page.waitForFunction(() => document.querySelectorAll(".lab-pictures img").length === 5, null, {timeout: 60000});
    const files = [];
    for (const name of ["one", "two"]) {
      const [download] = await Promise.all([page.waitForEvent("download"), page.click(`.lab-pictures a[download="${name}.png"]`)]);
      files.push(await download.path());
    }
    const upload = async (id, file, want) => {
      const box = page.locator(`[data-picture-check="${id}"]`);
      await box.locator("input").setInputFiles({name: "x.png", mimeType: "image/png", buffer: readFileSync(file)});
      await box.getByText(want).waitFor({timeout: 5000});
    };
    await upload("inverted_fern", files[1], /Not quite/);
    await upload("inverted_fern", files[0], /^Correct/);
    await upload("blurred_fern", files[1], /^Correct/);
    await upload("blurred_fern", new URL("../content/labs/image_processing/images/dot.png", import.meta.url), /should be 180 by 120/);
  }
  if (shots) {
    await page.setViewportSize({width: 390, height: 800});
    await page.goto(`${site}/fall26/labs/${lab}`);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, "lab scrolls sideways on a phone");
    await page.setViewportSize({width: 1100, height: 900});
    await page.screenshot({path: shots + "/lab-page.png", fullPage: true});
  }
  // Links to MIT's site show a notice first.
  await page.goto(`${site}/fall26/labs/${lab}`);
  await page.getByText("on their course site").click();
  await page.getByText("You are leaving Firehose").waitFor();
  if (shots) await page.screenshot({path: shots + "/leaving.png"});
  assert.equal(await page.getByText("Continue to MIT's site").getAttribute("href"), "https://py.mit.edu/fall26/labs/image_processing");
  await page.getByText("Stay on Firehose").click();
  await page.waitForURL("**/fall26/labs/image_processing");
  console.log("ok lab workspace");
  // Everything solved above is on the Progress page, also in a browser that knows only the login.
  const checkProgress = async page => {
    await page.goto(site + "/fall26/progress");
    await page.getByText("of 11 weekly readings complete").waitFor();
    const row = slug => page.locator(`[data-progress="${slug}"]`);
    await row("functions").getByText("✓ Complete").waitFor();
    await row("sat").getByText("In progress").waitFor();
    await row("sat").getByText("What is left").click();
    await row("sat").getByText("no tests passed yet").waitFor();
    assert.match(await row("image_processing").locator("[data-tests]").innerText(), process.env.LAB_SOLUTIONS ? /^(\d+) of \1$/ : /^[12] of \d+$/);
  };
  await page.goto(site + "/fall26/readings/design");
  await page.getByText("I have read this").click();
  await page.getByText("You have read this.").waitFor();
  await checkProgress(page);
  await page.locator('[data-progress="design"]').getByText("✓ Complete").waitFor();
  // Every reading whose questions all have answers here was solved above.
  assert.deepEqual(await page.locator('[data-progress] summary').evaluateAll(all => all.map(x => x.closest("tr").dataset.progress).filter(x => document.querySelector(`[data-progress="${x}"] a`).href.includes("/readings/"))), []);
  if (shots) await page.screenshot({path: shots + "/progress.png", fullPage: true});
  const elsewhere = await browser.newContext({viewport: {width: 390, height: 800}, storageState: {cookies: await context.cookies(), origins: []}});
  const phone = await elsewhere.newPage();
  await checkProgress(phone);
  assert.equal(await phone.evaluate(() => [...document.querySelectorAll(".cs_page_body *")].some(x => x.getBoundingClientRect().right > innerWidth)), false, "progress is cut off on a phone");
  if (shots) await phone.screenshot({path: shots + "/progress-phone.png", fullPage: true});
  await phone.goto(site + "/fall26/labs");
  await phone.getByText("In progress").first().waitFor();
  await phone.goto(site + "/fall26/progress");
  await phone.getByText("your instructor sees you as Student").waitFor();
  await phone.fill("[data-name-form] input", "Ada Example");
  await phone.click("[data-name-form] button");
  await phone.getByText("Your instructor sees you as Ada Example.").waitFor();
  await phone.goto(site + "/instructor");
  await phone.fill("input[name=code]", "local-instructor-code");
  await phone.click("button");
  await phone.getByText("Ada Example").click();
  await phone.locator('details tr:has(a[href="/fall26/readings/design"])').getByText("✓ Complete").waitFor();
  if (shots) await phone.screenshot({path: shots + "/instructor-phone.png", fullPage: true});
  assert.equal(await phone.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, "the instructor page scrolls sideways on a phone");
  await phone.getByText("Close this page").click();
  await phone.getByText("Instructor code").waitFor();
  console.log("ok progress");
  assert.deepEqual(problems, []);
} finally {
  await browser.close();
  server.kill();
}
