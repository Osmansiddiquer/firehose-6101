"""
Try this lab in a web page, using the code in your lab.py:

    python3 server.py

Then open http://localhost:6101 in your browser. After you change lab.py, reload
the page. Press Ctrl + C to stop. Anything that your code prints appears here.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())

import labs

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Try your code</title><style>body { font: 16px system-ui, sans-serif; margin: 2em auto; max-width: 60em; padding: 0 1em; }
button, select, input, textarea { font: inherit; } pre { white-space: pre-wrap; }</style>
<div id="gui"></div><pre id="problem" style="color: #a41621"></pre><script src="gui.js"></script><script>
firehoseGui(document.getElementById("gui"), async request => {
  const problem = document.getElementById("problem");
  const reply = await fetch("ask", {method: "POST", body: JSON.stringify(request)}).then(r => r.json(), () => ({message: "The server is not running."}));
  problem.textContent = reply.message;
  if (reply.message) throw Error(reply.message);
  return reply.view;
});</script></html>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, text, kind):
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/gui.js":
            with open("gui.js", encoding="utf-8") as file:
                self.reply(file.read(), "text/javascript")
        elif self.path == "/":
            self.reply(PAGE, "text/html")
        else:
            self.send_error(404)

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with open("lab.py", encoding="utf-8") as file:
            answer = labs.use_gui(file.read(), request)
        if answer["output"]:
            print(answer["output"], end="", flush=True)
        self.reply(json.dumps(answer), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Open http://localhost:6101 in your browser. Press Ctrl + C to stop.", flush=True)
    try:
        HTTPServer(("127.0.0.1", 6101), Handler).serve_forever()
    except KeyboardInterrupt:
        pass
