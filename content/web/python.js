/* window.firehosePython(options) runs a grader module in the sandboxed frame.
 * files() returns {path: text or ArrayBuffer}; it is only read when Python starts. */
(() => {
  "use strict";
  let frame = null, count = 0;
  const jobs = new Map();
  const open = () => frame ||= new Promise(resolve => {
    const node = Object.assign(document.createElement("iframe"), {src: "/reading-runner", hidden: true, title: "Python runner"});
    node.setAttribute("sandbox", "allow-scripts");
    addEventListener("message", ({source, data}) => {
      if (source !== node.contentWindow || data?.channel !== "firehose-reading") return;
      if (data.ready) return resolve(node.contentWindow);
      const job = jobs.get(data.id);
      if (!job) return;
      if (data.status) return job.status?.(data.status);
      if (data.progress) return job.progress?.(data.progress);
      jobs.delete(data.id);
      data.error ? job.reject(Object.assign(Error(data.error), {timedOut: data.timedOut})) : job.resolve(data.result);
    });
    document.body.append(node);
  });
  window.firehosePython = async ({module, files, request, status, progress, signal}) => {
    status?.("Loading Python (the first time takes a few seconds)…");
    const contents = await files(), target = await open(), id = ++count;
    return new Promise((resolve, reject) => {
      jobs.set(id, {resolve, reject, status, progress});
      signal?.addEventListener("abort", () => target.postMessage({channel: "firehose-reading", stop: id}, "*"));
      target.postMessage({channel: "firehose-reading", id, module, files: contents, request}, "*");
    });
  };
})();
