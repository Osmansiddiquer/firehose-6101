"""Integrate independently written lab instructions and local browser workspace."""
from html import escape
from pathlib import Path
import json
from lxml import html
ROOT=Path(__file__).resolve().parent
def prepare(course):
    content={}
    for n in range(1,4):
        f=ROOT/f"labs{n}.json"
        for k,v in json.loads(f.read_text()).items():
            if k in content:raise ValueError(k)
            root=html.fragment_fromstring(v,create_parent="div")
            allowed={"h2","h3","h4","p","ul","ol","li","pre","code","strong","em","b","i","table","thead","tbody","tr","td","th","blockquote","br","hr","a","span","div","sup","sub","dl","dt","dd"}
            for x in root.iterdescendants():
                if not isinstance(x.tag,str) or x.tag not in allowed:raise ValueError(f"Unexpected instruction element: {x.tag}")
                for a in x.attrib:
                    if a not in {"id","class","href","colspan","rowspan"} or a=="href" and not x.get(a).startswith(("https://py.mit.edu/","https://hz.mit.edu/","https://www.gutenberg.org/","#")):raise ValueError(f"Unexpected lab attribute: {a}")
            content[k]=v
    expected={x["id"] for x in course["labs"]}
    if set(content)!=expected:raise ValueError("Lab guide coverage mismatch: "+str(set(content)^expected))
    patches={}; downloads={}
    for r in course["labs"]:
        slug=r["id"]; e=escape(slug);src=escape(r["source"],quote=True);zip_url=escape(r["zips"][0]["url"],quote=True)
        downloads[slug]=r["zips"][0]["url"]
        previous=""
        if slug in {"image_processing_2","lisp_2"}:
            prev={"image_processing_2":"image_processing","lisp_2":"lisp_1"}[slug]
            previous=f'<button type="button" data-previous="{prev}">Copy saved previous-lab code</button> '
        scheme=""
        if slug=="lisp_2":
            scheme='<h3>Scheme library file</h3><p>Edit your required <code>test_files/map_filter_reduce.scm</code> here, then run the public tests.</p><label for="fh-scheme">map_filter_reduce.scm</label><textarea id="fh-scheme" data-scheme rows="12" spellcheck="false" style="width:100%;font-family:monospace;tab-size:4;"></textarea><p><button type="button" data-export-scheme>Download Scheme file</button></p>'
        body=f'''<h2>Table of Contents</h2><ul><li><a href="#preparation">1) Preparation and assignment</a></li><li><a href="#running-tests">2) Code workspace and tests</a></li><li><a href="#record-run">3) Record a Test Run</a></li></ul>
<h2 id="preparation">1) Preparation and assignment</h2><p><a href="#running-tests">Go directly to the code workspace.</a> The implementation guide below is Firehose's independently worded companion to the original lab; it preserves the public API and task requirements. <a href="{src}">Original lab and additional resources</a> are available for reference.</p>
<div data-lab-guide>{content[slug]}</div>
<h2 id="running-tests">2) Code workspace and tests</h2>
<p>The original public lab archive is transferred on demand from the 6.101 course site. Your edits and test execution remain on this device; no source code is sent to Firehose. You can also use the <a href="{zip_url}">official ZIP download</a> and select that file manually.</p>
<div data-browser-lab="{e}">
<p><button type="button" data-start-lab>Start lab: get original files</button></p>
<details><summary>Manual file import</summary><p><a href="{zip_url}">Download the official ZIP</a>, then select it below.</p><p><label>Official lab ZIP: <input type="file" data-zip accept=".zip,application/zip"></label></p><p><label>Import an existing lab.py: <input type="file" data-code accept=".py,text/x-python"></label></p></details>
<h3>Edit lab.py</h3><p>On the first import, the original starter is loaded automatically if available. Subsequent edits are saved in this browser; download your code regularly.</p>
<label for="fh-editor">lab.py</label><textarea id="fh-editor" data-editor rows="24" spellcheck="false" style="box-sizing:border-box;width:100%;font-family:ui-monospace,Consolas,monospace;tab-size:4;"></textarea>
<p><button type="button" data-export-code>Download lab.py</button> <button type="button" data-load-starter>Reload original starter</button> {previous}</p><p data-editor-status role="status"></p>
{scheme}
<p><button type="button" data-run>Run locally</button> <button type="button" data-cancel hidden>Stop run</button> <button type="button" data-reset>Forget local files</button></p>
<p data-browser-config></p><p data-browser-status role="status"></p><div data-browser-results></div><button type="button" data-browser-export hidden>Download report</button></div>
<h3>Alternative: your own Python installation</h3><p>Download and extract the official ZIP. Place the <a href="/firehose-check.py">Firehose test runner</a> and <a href="/firehose-efficiency.py">efficiency rules</a> beside <code>test.py</code>. Install the lab dependencies, including pytest, as described in the <a href="https://py.mit.edu/fall26/info/infrastructure">course infrastructure guide</a> then run:</p>
<pre><code>python firehose_check.py --lab {e} --profile --efficiency</code></pre><p>The runner records correctness and optional profiling diagnostics in firehose-report.json.</p>'''
        patches[f"/fall26/labs/{slug}"]=body
    assets={}
    for name,source,mime in [
    ("browser.js","browser-editor.js","text/javascript; charset=utf-8"),
    ("browser-frame.js","browser-frame.js","text/javascript; charset=utf-8"),
    ("zip-starter.js","zip-starter.js","text/javascript; charset=utf-8"),
    ("firehose-check.py","firehose_check.py","text/x-python; charset=utf-8")]:
        assets[("/assets/" if name.endswith(".js") else "/")+name]={"type":mime,"text":(ROOT/"lib"/source).read_text()}
    return patches,assets,downloads
