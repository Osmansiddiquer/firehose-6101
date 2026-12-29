/* Runs student Python in a worker, inside a sandboxed frame with no access to the site.
 * A request names a grader module; its grade() may send progress through EMIT. */
(() => {
  "use strict";
  const work = () => {
    const root = "https://python.invalid/"; // never contacted: every file is already here
    let ready = null;
    const setUp = python => {
      const type = name => name.endsWith(".wasm") ? "application/wasm" : name.endsWith(".js") ? "text/javascript" : "application/octet-stream";
      self.fetch = async address => {
        const name = String(address?.url || address).split("/").pop();
        return python[name] ? new Response(python[name], {headers: {"content-type": type(name)}}) : new Response(null, {status: 404});
      };
      for (const name of ["pyodide.js", "pyodide.asm.js"]) importScripts(URL.createObjectURL(new Blob([python[name]], {type: type(name)})));
    };
    self.onmessage = async ({data}) => {
      try {
        ready ||= (async () => {
          setUp(data.python);
          const py = await loadPyodide({indexURL: root});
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
        const text = String(err?.message || err).slice(-300), deep = /call stack|recursion/i.test(text);
        self.postMessage({id: data.id, crashed: true, error: deep ? "Stopped: there were too many calls inside each other for this browser. Does your function call itself without ever reaching a base case? If you are sure that it is right, try the test on your computer, where there is more room." : text});
      }
    };
  };
  const LIMIT = 30;
  const url = URL.createObjectURL(new Blob([`(${work})()`], {type: "text/javascript"}));
  let worker = null, timer = null, python = null;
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
    if (data.python) return void (python = data.python);
    if (data.stop) return stop(data.stop, "Stopped.");
    const fresh = !worker;
    if (fresh) {
      try { worker = new Worker(url); } catch (err) { return stop(data.id, "This browser could not start Python: " + err.message); }
      worker.onmessage = ({data: reply}) => {
        if (reply.started || reply.progress) {
          watch(reply.started || reply.id);
          send(reply.started ? {id: reply.started, status: "Running your code…"} : reply);
        } else {
          clearTimeout(timer);
          if (reply.crashed) { worker.terminate(); worker = null; } // the next run gets a fresh Python
          send(reply);
        }
      };
      worker.onerror = event => stop(data.id, "Python could not start in this browser. " + (event.message || ""));
    }
    timer = setTimeout(() => stop(data.id, "Python took too long to start. Close other tabs and try again."), 90000);
    worker.postMessage(fresh ? {...data, python} : data);
  });
  send({ready: true});
})();
