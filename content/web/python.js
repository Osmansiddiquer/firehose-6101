/* window.firehosePython(options) runs a grader module in the sandboxed frame.
 * files() returns {path: text or ArrayBuffer}; it is only read when Python starts.
 *
 * This page downloads Python and hands it to the frame. The frame cannot keep files
 * between visits, but this page can, so the download happens once per device. */
(() => {
  "use strict";
  const VERSION = "0.29.3", CDN = `https://cdn.jsdelivr.net/pyodide/v${VERSION}/full/`;
  const SIZES = {"pyodide.js": 18597, "pyodide.asm.js": 1074322, "pyodide.asm.wasm": 8647684, "python_stdlib.zip": 2423989, "pyodide-lock.json": 120010};
  const TOTAL = Object.values(SIZES).reduce((a, b) => a + b);
  const jobs = new Map();
  let ready = null, count = 0, status = () => {};

  /* Download one file, giving up only if nothing arrives for 30 seconds. */
  const fetchFile = async (name, received) => {
    const control = new AbortController();
    let timer;
    const alive = () => { clearTimeout(timer); timer = setTimeout(() => control.abort(), 30000); };
    alive();
    try {
      const reply = await fetch(CDN + name, {signal: control.signal});
      if (!reply.ok) throw Error("status " + reply.status);
      if (!reply.body) return await reply.arrayBuffer();
      const reader = reply.body.getReader(), chunks = [];
      for (;;) {
        const {done, value} = await reader.read();
        if (done) return await new Blob(chunks).arrayBuffer();
        alive();
        chunks.push(value);
        received(value.length);
      }
    } catch {
      throw Error("Python could not be downloaded. Check your connection and try again.");
    } finally {
      clearTimeout(timer);
    }
  };
  const download = async () => {
    const store = await window.caches?.open("firehose-python-" + VERSION).catch(() => null);
    let bytes = 0;
    const received = n => {
      bytes += n;
      status(`Downloading Python, one time only: ${Math.min(99, Math.round(100 * bytes / TOTAL))}%`);
    };
    return Object.fromEntries(await Promise.all(Object.keys(SIZES).map(async name => {
      const saved = await store?.match(CDN + name).catch(() => null);
      if (saved) return [name, await saved.arrayBuffer()];
      const data = await fetchFile(name, received);
      await store?.put(CDN + name, new Response(data.slice(0))).catch(() => {}); // no room, or private browsing
      return [name, data];
    })));
  };

  const openFrame = () => new Promise((resolve, reject) => {
    const node = Object.assign(document.createElement("iframe"), {src: "/reading-runner", hidden: true, title: "Python runner"});
    node.setAttribute("sandbox", "allow-scripts");
    const timer = setTimeout(() => {
      removeEventListener("message", listen);
      node.remove();
      reject(Error("The Python runner did not open. Reload the page and try again."));
    }, 30000);
    const listen = ({source, data}) => {
      if (source !== node.contentWindow || data?.channel !== "firehose-reading") return;
      if (data.ready) { clearTimeout(timer); return resolve(node.contentWindow); }
      const job = jobs.get(data.id);
      if (!job) return;
      if (data.status) return job.status?.(data.status);
      if (data.progress) return job.progress?.(data.progress);
      jobs.delete(data.id);
      data.error ? job.reject(Object.assign(Error(data.error), {testFailed: data.timedOut || data.crashed})) : job.resolve(data.result);
    };
    addEventListener("message", listen);
    document.body.append(node);
  });
  const start = async () => {
    const [target, python] = await Promise.all([openFrame(), download()]);
    target.postMessage({channel: "firehose-reading", python}, "*", Object.values(python));
    return target;
  };

  window.firehosePython = async ({module, files, request, status: say, progress, signal}) => {
    status = text => say?.(text);
    status("Loading Python…");
    window.firehoseLoggedOut?.(); // no need to wait: it only shows a notice
    const stopped = new Promise((_, reject) => signal?.addEventListener("abort", () => reject(Error("Stopped."))));
    stopped.catch(() => {});
    ready ||= start().catch(err => { ready = null; throw err; });
    const [contents, target] = await Promise.race([Promise.all([files(), ready]), stopped]).catch(async err => {
      throw await window.firehoseLoggedOut?.() ? Error("You are not logged in. Log in, and then run your code again.") : err;
    });
    status("Starting Python…");
    const id = ++count;
    return new Promise((resolve, reject) => {
      jobs.set(id, {resolve, reject, status: say, progress});
      signal?.addEventListener("abort", () => target.postMessage({channel: "firehose-reading", stop: id}, "*"));
      target.postMessage({channel: "firehose-reading", id, module, files: contents, request}, "*");
    });
  };
})();
