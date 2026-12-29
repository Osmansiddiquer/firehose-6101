"""Build native CAT-SOOP content directories from the approved local snapshot."""
import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html as lh

ROOT = Path(__file__).resolve().parent
MIT = "https://py.mit.edu/fall26"
L = "https://creativecommons.org/licenses/by-sa/4.0/"
LAB_WEEKS = (0,1,2,3,4,5,7,8,9,10,11)
WEEKLY_READING_WEEKS = (0,1,2,3,4,5,7,8,9,10,11)

def h(s):
    return html.escape(str(s), quote=True)

def link(url, title):
    return f'<a href="{h(url)}">{h(title)}</a>'

def mit_url(url, prefix="/fall26"):
    x = urlsplit(url)
    if x.scheme != "https" or x.netloc != "py.mit.edu" or not x.path.startswith(prefix):
        raise ValueError("Unexpected source URL")
    return url

def approved_html(src):
    # The upstream snapshot is allowlist sanitized already. Defense in depth:
    # CAT-SOOP interprets Python/include/question tags in trusted content,
    # so use plain rendered reading HTML only; never feed authoring directives.
    node=lh.fragment_fromstring(src, create_parent="div")
    allowed=set("a abbr article aside b blockquote br caption center cite code col colgroup dd del details div dl dt em figcaption figure h1 h2 h3 h4 h5 h6 hr i img kbd li mark ol p pre q s samp section small source span strong sub summary sup table tbody td th thead tr u ul var video wbr".split())
    math=set("math mi mn mo mtext mspace ms mfrac msqrt mroot mstyle merror mpadded mphantom mfenced menclose mrow msub msup msubsup munder mover munderover mmultiscripts mprescripts none mtable mtr mtd semantics annotation".split())
    attrs=set("class id title alt width height rowspan colspan start reversed open align href rel src loading referrerpolicy controls playsinline preload type xmlns display mathvariant mathsize stretchy fence separator accent accentunder lspace rspace columnalign rowalign linebreak intent encoding linethickness columnspan rowspan".split())
    for x in list(node.iterdescendants()):
        if not isinstance(x.tag, str):
            x.getparent().remove(x)
            continue
        if x.tag not in allowed|math:
            x.drop_tree()
            continue
        for k in list(x.attrib):
            if k not in attrs or k in {"src","href"} and x.tag not in {"a","img","video","source"}:
                del x.attrib[k]
        if "href" in x.attrib:
            u=x.get("href")
            if u.startswith("/readings/"):
                x.set("href","/fall26"+u)
            elif not (u.startswith(("#","https://","http://")) or re.fullmatch(r"/fall26/readings/[a-z0-9_]+(?:#[\w.-]+)?",u)):
                del x.attrib["href"]
        if "src" in x.attrib:
            u=urlsplit(x.get("src"))
            if u.scheme!="https" or u.netloc!="py.mit.edu" or not u.path.startswith("/_static/"):
                del x.attrib["src"]
    return lh.tostring(node, encoding="unicode", method="html")

def main(output):
    course=json.loads((ROOT/"course.json").read_text())
    if course["license"]!=L:
        raise ValueError("Reading license verification missing")
    output.mkdir(parents=True,exist_ok=True)
    def page(slug,title,body):
        path=output/slug
        path.mkdir(parents=True,exist_ok=True)
        for piece in slug.split("/") if slug else ():
            if not re.fullmatch(r"[a-z0-9_]+",piece):
                raise ValueError("Invalid course route")
        title = h(title)
        name = title+" | 6.101 Fall 2026"
        p = path/"preload.py"
        prior=p.read_text() if slug=="" and p.is_file() and "cs_top_menu =" in p.read_text() else ""
        if prior:
            prior="\n".join(x for x in prior.splitlines() if not x.startswith(("cs_title = ","cs_content_header = ")))+"\n"
        p.write_text(prior+f"cs_title = {name!r}\ncs_content_header = {title!r}\n")
        (path/"content.xml").write_text(body,encoding="utf-8")
    # Full native CAT-SOOP navigation. MIT-only staff pages remain links.
    info = [{"text":t,"link":MIT+"/info/"+s} for t,s in (
        ("Basics and Schedule","basics"),("Grading Policies","grading"),("Academic Integrity","academic_integrity"),
        ("Getting Help","help"),("Infrastructure","infrastructure"),("Staff List","staff"))]
    menu = [
        {"text":"Information","link":info},
        {"text":"Materials","link":[{"text":"Calendar","link":MIT+"/calendar"},{"text":"Readings","link":"/fall26/readings"},{"text":"Labs","link":"/fall26/labs"}]},
        {"text":"Progress","link":"/fall26/progress"},
    ]
    (output/"preload.py").write_text(
      'cs_auth_required = False\ncs_header = "Firehose OCW · 6.101"\n'
      +f"cs_top_menu = {menu!r}\n"
      +'cs_footer = \'<p>Firehose OCW is an independent self-study community. <a href="/firehose-source.zip">Download corresponding source</a>.</p>\'\n'
      +'cs_scripts = \'<script defer src="/assets/progress.js"></script><script defer src="/assets/browser.js"></script>\'\n')
    page("","Fundamentals of Programming (Fall 2026)",
        '<h2>Course materials</h2><ul><li><a href="/fall26/readings">Course Readings</a></li><li><a href="/fall26/labs">Lab Assignments</a></li>'
        '<li><a href="/fall26/progress">Progress</a></li></ul>'
        '<h2>Getting started</h2><p>Pick a lab, get its original starter files, and run the public tests on your computer. Save the report to track your progress. There are no deadlines or external accounts required for this self-study group.</p>')
    labs=course["labs"]
    lab_items = [f'<li>Week {week}: {link("/fall26/labs/"+row["id"],row["title"])}</li>' for week,row in zip(LAB_WEEKS,labs,strict=True)]
    page("labs","Lab Assignments","<ul>"+"".join(lab_items[:6])+"</ul><ul>"+"".join(lab_items[6:])+"</ul>")
    for row in labs:
        slug=row["id"]
        response = '<h2>Table of Contents</h2><ul><li><a href="#preparation">1) Preparation</a></li><li><a href="#running-tests">2) Running Tests</a></li><li><a href="#record-run">3) Record a Test Run</a></li></ul>'
        response += (
          '<h2 id="preparation">1) Preparation</h2>'
          f'<p>{h(row["hint"])}</p><ul><li>{link(mit_url(row["source"]), "Original lab write-up")}</li>'
          + "".join(f'<li>{link(mit_url(z["url"]),z["title"])}</li>' for z in row["zips"])
          +f'<li>{link(mit_url(course["setup"]),"Original infrastructure instructions")}</li></ul>'
          '<h2 id="running-tests">2) Running Tests</h2><p>For browser-only testing, get the original official lab ZIP above, then import it here. You may add your edited lab.py separately. The browser stores your files and reports locally and runs the public tests in a private, isolated Python process.</p>'
          f'<div data-browser-lab="{h(slug)}"><p><label>Official lab ZIP: <input type="file" data-zip accept=".zip,application/zip"></label></p><p><label>Edited lab.py (optional): <input type="file" data-code accept=".py,text/x-python"></label></p>'
          '<p><button type="button" data-run>Run locally</button> <button type="button" data-cancel hidden>Stop run</button> <button type="button" data-reset>Forget local files</button></p>'
          '<p data-browser-config></p><p data-browser-status role="status"></p><div data-browser-results></div><button type="button" data-browser-export hidden>Download report</button></div>'
          '<h3>Alternative: run on your own Python installation</h3><p>Download and extract the official ZIP. Put the '
          '<a href="/firehose-check.py">Firehose test runner</a> and <a href="/firehose-efficiency.py">efficiency rules</a> next to <code>test.py</code>. '
          'Install the lab dependencies per the original write-up, including pytest, and run:</p>'
          f'<pre><code>python firehose_check.py --lab {h(slug)} --profile --efficiency</code></pre>'
          '<p>The runner executes the distributed pytest cases and produces <code>firehose-report.json</code>, '
          'including local function timings (optional). No Python source is uploaded.</p>'
          '<h2 id="record-run">3) Record a Test Run</h2>'
          f'<div data-firehose-lab="{h(slug)}">'
          '<label>Choose your test report: <input type="file" accept=".json,application/json" data-report-file></label> '
          '<button type="button" data-save>Save report</button><p role="status" data-status></p>'
          '<div data-runs></div></div><p>These are self-reported practice results, not server-verified grades. Only the public tests are used; these are independent practice checks.</p>'
        )
        page("labs/"+slug,row["title"],response)
    readings=course["readings"]
    weekly=[f'<li>Week {w}: {link("/fall26/readings/"+r["id"],r["title"])}</li>' for w,r in zip(WEEKLY_READING_WEEKS,readings[:11],strict=True)]
    extra="".join(f'<li>{link("/fall26/readings/"+r["id"],r["title"])}</li>' for r in readings[11:])
    practice=[]
    for r in readings:
        for p in r.get("practice",[]):
            practice.append(f'<li>{link(mit_url(p["source"]),r["title"]+": "+p["title"])}</li>')
    page("readings","Course Readings","<h2>Weekly Readings</h2><ul>"+"".join(weekly[:6])+"</ul><ul>"+"".join(weekly[6:])+"</ul>"
         "<h2>Additional General-Purpose Readings</h2><ul>"+extra+"</ul><h2>Optional Extra Practice Problems</h2><ul>"+"".join(practice)+"</ul>"
         f'<h2>License and Acknowledgements</h2><p>Course readings by the MIT 6.101 staff, reused under {link(L,"CC BY-SA 4.0")} except where otherwise noted. '
         f'{link(MIT+"/readings","Original license and acknowledgements")}.</p>')
    for row in readings:
        body=approved_html(row["html"]) if row.get("html") else "<p>This reading is available on the original course site.</p>"
        cc = f'Adapted from {link(mit_url(row["source"]),row["title"])} by the MIT 6.101 course staff under {link(L,"CC BY-SA 4.0")} except where otherwise noted.'
        page("readings/"+row["id"],row["title"], body+'<h2>Source and License</h2><p>'+cc+
             ' Rendering was adapted; unsupported interactive widgets and restricted course features are not reproduced.</p>')
    page("progress","Progress",'<p>Test reports are private to your Firehose session. '
         'To recover server-saved reports on another device, keep your recovery key private. Browser files and history stay on this device and site. Export reports and keep copies of source files before clearing browser storage.</p>'
         '<details><summary>Recovery key</summary><p><button type="button" data-recovery>Show my recovery key</button> '
         '<code data-recovery-value></code></p></details><h2>Local Browser Test Runs</h2><div data-browser-history><p>Loading…</p></div><h2>Saved Server Reports (self-reported)</h2><div data-firehose-progress><p>Loading…</p></div>')

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=ROOT/"courses"/"fall26")
    main(p.parse_args().output)
