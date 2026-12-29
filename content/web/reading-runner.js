/* Runs student Python in a worker, inside a sandboxed frame with no access to the site. */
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
          for (const [name, text] of Object.entries(data.files)) py.FS.writeFile(name, text);
          py.runPython("import sys, os; sys.path.insert(0, os.getcwd())");
          return py;
        })();
        const py = await ready;
        self.postMessage({started: data.id});
        py.globals.set("request", JSON.stringify(data.request));
        const result = py.runPython("import json, readings; json.dumps(readings.grade(**json.loads(request)))");
        self.postMessage({id: data.id, result: JSON.parse(result)});
      } catch (err) {
        ready = null;
        self.postMessage({id: data.id, error: String(err?.message || err).slice(-300)});
      }
    };
  };
  const url = URL.createObjectURL(new Blob([`(${work})()`], {type: "text/javascript"}));
  let worker = null, timer = null;
  const send = value => parent.postMessage({channel: "firehose-reading", ...value}, "*");
  const stop = (id, error) => {
    clearTimeout(timer);
    worker?.terminate();
    worker = null;
    send({id, error});
  };
  addEventListener("message", ({source, data}) => {
    if (source !== parent || data?.channel !== "firehose-reading") return;
    if (!worker) {
      worker = new Worker(url);
      worker.onmessage = ({data: reply}) => {
        clearTimeout(timer);
        if (reply.started) {
          timer = setTimeout(() => stop(reply.started, "Stopped after 30 seconds. Your code may be stuck in a loop."), 30000);
          send({id: reply.started, status: "Running your code…"});
        } else send(reply);
      };
      worker.onerror = () => stop(data.id, "Python could not load. Check your connection and try again.");
    }
    timer = setTimeout(() => stop(data.id, "Python took too long to load. Check your connection and try again."), 90000);
    worker.postMessage(data);
  });
  send({ready: true});
})();
