/* Runs student Python in a worker, inside a sandboxed frame with no access to the site.
 * A request names a grader module; its grade() may send progress through EMIT. */
(() => {
  "use strict";
  const work = () => {
    const cdn = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
    let ready = null;
    self.onmessage = async ({data}) => {
      try {
        ready ||= (async () => {
          importScripts(cdn + "pyodide.js");
          const py = await loadPyodide({indexURL: cdn});
          for (const [name, content] of Object.entries(data.files)) {
            if (name.includes("/")) py.FS.mkdirTree(name.slice(0, name.lastIndexOf("/")));
            py.FS.writeFile(name, typeof content === "string" ? content : new Uint8Array(content));
          }
          py.runPython("import sys, os; sys.path.insert(0, os.getcwd())");
          return py;
        })();
        const py = await ready;
        self.postMessage({started: data.id});
        py.globals.set("request", JSON.stringify(data.request));
        py.globals.set("module_name", data.module);
        py.globals.set("emit", text => self.postMessage({id: data.id, progress: JSON.parse(text)}));
        const result = py.runPython(`
import importlib, json
module = importlib.import_module(module_name)
module.EMIT = emit
json.dumps(module.grade(**json.loads(request)))`);
        self.postMessage({id: data.id, result: JSON.parse(result)});
      } catch (err) {
        ready = null;
        self.postMessage({id: data.id, error: String(err?.message || err).slice(-300)});
      }
    };
  };
  const LIMIT = 30;
  const url = URL.createObjectURL(new Blob([`(${work})()`], {type: "text/javascript"}));
  let worker = null, timer = null;
  const send = value => parent.postMessage({channel: "firehose-reading", ...value}, "*");
  const stop = (id, error, timedOut) => {
    clearTimeout(timer);
    worker?.terminate();
    worker = null;
    send({id, error, timedOut});
  };
  const watch = id => {
    clearTimeout(timer);
    timer = setTimeout(() => stop(id, `Stopped after ${LIMIT} seconds. Your code may be stuck in a loop.`, true), LIMIT * 1000);
  };
  addEventListener("message", ({source, data}) => {
    if (source !== parent || data?.channel !== "firehose-reading") return;
    if (data.stop) return stop(data.stop, "Stopped.");
    if (!worker) {
      worker = new Worker(url);
      worker.onmessage = ({data: reply}) => {
        if (reply.started || reply.progress) {
          watch(reply.started || reply.id);
          send(reply.started ? {id: reply.started, status: "Running your code…"} : reply);
        } else {
          clearTimeout(timer);
          send(reply);
        }
      };
      worker.onerror = () => stop(data.id, "Python could not load. Check your connection and try again.");
    }
    timer = setTimeout(() => stop(data.id, "Python took too long to load. Check your connection and try again."), 90000);
    worker.postMessage(data);
  });
  send({ready: true});
})();
