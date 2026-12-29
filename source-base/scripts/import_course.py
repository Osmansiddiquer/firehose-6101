"""Build-time importer. MIT readings CC BY-SA 4.0; lab pages are inspected for link metadata only."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
import json, re
from lxml import etree, html
try:
    from latex2mathml.converter import convert as mathml
except ImportError:
    mathml = None

BASE = "https://py.mit.edu/fall26/"
READING_LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
LAB_HINTS = {
    "image_processing": "Work with pixels, image transforms, and kernels.",
    "image_processing_2": "Build more image filters, including transformations at the boundaries.",
    "bacon": "Explore connections in an actor graph and reconstruct paths.",
    "snekoban": "Model a puzzle as states, then search for a solution.",
    "autocomplete": "Build a prefix-based index and use it to suggest words.",
    "mice": "Reason about game state and interactions on a grid.",
    "sat": "Work with Boolean formulas and a recursive search solver.",
    "spreadsheet": "Evaluate formulas and manage dependencies between cells.",
    "symbolic_algebra": "Represent expressions as trees and manipulate them symbolically.",
    "lisp_1": "Tokenize, parse, and evaluate a small Lisp-like language.",
    "lisp_2": "Extend the interpreter with functions and more language features.",
}
SETUP = "https://py.mit.edu/fall26/info/infrastructure"
TAGS = set("a abbr article aside b blockquote br caption center cite code col colgroup dd del details div dl dt em figcaption figure h1 h2 h3 h4 h5 h6 hr i img kbd li mark ol p pre q s samp section small span strong sub summary sup table tbody td th thead tr u ul var video source wbr".split())
DROP = set("script style link meta iframe object embed form button textarea input select option svg math audio template noscript".split())
SAFE_ATTR = set("class id title alt width height rowspan colspan start reversed open align".split())

def get(url):
    with urlopen(Request(url, headers={"User-Agent": "Firehose OCW course link/reading importer"}), timeout=25) as response:
        if urlsplit(response.url).hostname != "py.mit.edu":
            raise ValueError("unexpected redirect: " + response.url)
        return html.fromstring(response.read(2_000_001))

def normalized(el):
    return " ".join(el.itertext()).strip()

def catalog(category):
    doc = get(BASE + category)
    body = doc.xpath('//div[@class="cs_page_body"]')[0]
    entries = []
    prefix = "/fall26/" + category + "/"
    for a in body.xpath(".//a[@href]"):
        url = urljoin(BASE, a.get("href"))
        parsed = urlsplit(url)
        if parsed.hostname != "py.mit.edu" or not parsed.path.startswith(prefix):
            continue
        slug = parsed.path[len(prefix):].strip("/")
        if not re.fullmatch(r"[a-z][a-z0-9_]+", slug) or any(x["id"] == slug for x in entries):
            continue
        title = " ".join(normalized(a).split())
        if title:
            entries.append({"id":slug, "title":title, "source":BASE + category + "/" + slug})
    if category == "readings":
        license_links = [x.rstrip("/").replace("http://", "https://") for x in body.xpath(".//a/@href")]
        text = " ".join(body.text_content().lower().split())
        if READING_LICENSE.rstrip("/") not in license_links or "except where otherwise noted" not in text:
            raise ValueError("MIT reading index no longer confirms expected license; review before importing")
    if category == "readings":
        for a in body.xpath(".//a[@href]"):
            parsed = urlsplit(urljoin(BASE,a.get("href")))
            title = " ".join(normalized(a).split())
            if parsed.hostname != "py.mit.edu" or not parsed.path.startswith("/fall26/practice/"):
                continue
            match=next((entry for entry in entries if title.startswith(entry["title"]+": ")),None)
            if match:
                match.setdefault("practice",[]).append({"title":title[len(match["title"])+2:],"source":parsed.geturl()})
    if not entries:
        raise ValueError("empty MIT index: " + category)
    return entries

def lab(entry):
    page = get(entry["source"])
    zip_links = []
    for anchor in page.xpath('//div[@class="cs_page_body"]//a[@href]'):
        path = urlsplit(urljoin(entry["source"], anchor.get("href")))
        if path.scheme == "https" and path.hostname == "py.mit.edu" and path.path == "/fall26/lab_distribution.zip":
            url = path.geturl()
            if url not in [z["url"] for z in zip_links]:
                zip_links.append({"title": normalized(anchor), "url":url})
    return {**entry, "zips":zip_links, "hint":LAB_HINTS.get(entry["id"],"Follow MIT's lab write-up and run the distributed tests.")}

def reading(entry):
    url = entry["source"]
    doc = get(url)
    body = doc.xpath('//div[@class="cs_page_body"]')[0]
    for el in body.xpath('.//script|.//style|.//comment()'):
        if el.getparent() is not None:
            if hasattr(el,"drop_tree"):
                el.drop_tree()
            else:
                el.getparent().remove(el)
    # Validate the individual article's license as well as the index. Hold pages with
    # separately declared media/text terms for manual review rather than importing.
    license_match = [a for a in doc.xpath('//a[@href]') if a.get("href","").rstrip("/").replace("http://","https://") == READING_LICENSE.rstrip("/")]
    raw = body.text_content()
    if not license_match or re.search(r"\b(?:all rights reserved|used with permission|copyright ©|licensed under)\b",raw,re.I):
        return {**entry,"html":None,"reason":"See MIT for this reading and its source terms."}
    for el in list(body.iterdescendants()):
        if not isinstance(el.tag,str) or el.getparent() is None:
            continue
        ident = el.get("id","")
        classes = el.get("class","").split()
        if el.tag in DROP or ident == "catsoop_login_box" or ident.endswith(("_message","_nsubmits_left","_solution_container")) or "loading" in classes:
            el.drop_tree()
            continue
        if el.tag not in TAGS:
            el.drop_tag()
            continue
        for key in list(el.attrib):
            if (key not in SAFE_ATTR and not (el.tag == "a" and key == "href")
                and not (el.tag in ("img","video","source") and key == "src")
                and not (el.tag == "source" and key == "type")):
                del el.attrib[key]
        if el.tag == "a" and "href" in el.attrib:
            href = el.get("href")
            resolved = urlsplit(urljoin(url, href))
            if href.startswith("#"):
                continue
            if resolved.scheme not in ("https","http") or "loginaction" in resolved.query:
                del el.attrib["href"]
                continue
            if resolved.hostname == "py.mit.edu" and re.fullmatch(r"/fall26/readings/[a-z0-9_]+",resolved.path):
                slug = resolved.path.rsplit("/",1)[1]
                el.set("href","/readings/"+slug+("#"+resolved.fragment if resolved.fragment else ""))
            else:
                el.set("href",resolved.geturl())
                el.set("rel","noreferrer")
        if el.tag == "img":
            resolved = urlsplit(urljoin(url,el.get("src","")))
            if resolved.scheme != "https" or resolved.hostname != "py.mit.edu" or not resolved.path.startswith("/_static/"):
                el.drop_tree()
            else:
                el.set("src",resolved.geturl())
                el.set("loading","lazy")
                el.set("referrerpolicy","no-referrer")
        if el.tag in ("source","video"):
            if el.tag == "video":
                el.set("controls","")
                el.set("playsinline","")
                el.set("preload","none")
            if el.get("src"):
                resolved = urlsplit(urljoin(url,el.get("src")))
                if (resolved.scheme == "https" and resolved.hostname == "py.mit.edu"
                    and resolved.path.startswith("/_static/fall26/readings/")
                    and resolved.path.endswith((".mp4",".webm",".ogg"))):
                    el.set("src",resolved.geturl())
                else:
                    del el.attrib["src"]
                    if el.tag == "source":
                        el.drop_tree()
    if mathml:
        for el in body.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " cs_math_to_render ")]'):
            tex = el.text_content().strip()
            if not tex or len(tex)>10000:
                continue
            try:
                markup = mathml(tex,display="block" if "cs_displaymath" in el.get("class","").split() else "inline")
                math=etree.fromstring(markup.encode(),etree.XMLParser(resolve_entities=False,no_network=True))
                if any((not isinstance(x.tag,str) or not x.tag.startswith("{http://www.w3.org/1998/Math/MathML}")
                    or x.tag.endswith(("}script","}annotation-xml"))
                    or any(a.lower().startswith("on") or a.endswith("href") or a == "style" for a in x.attrib)) for x in math.iter()):
                    continue
                # Serialize as unprefixed MathML for the browser’s HTML parser.
                fragment=html.fragment_fromstring(etree.tostring(math,encoding="unicode"))
                for child in list(el):
                    el.remove(child)
                el.text=None
                el.append(fragment)
            except Exception:
                pass  # retain original TeX visibly on unsupported syntax
    body.attrib.clear()
    for el in body.xpath('.//h1|.//h2'):
        if " ".join(el.text_content().split()) == entry["title"]:
            el.drop_tree()
            break
    page = html.tostring(body,encoding="unicode",method="html")
    if len(page) < 1000 or re.search(r"<script\b| (?:onclick|onload)=",page,re.I):
        raise ValueError("unexpected sanitized output for " + entry["id"])
    return {**entry,"html":page}

def main():
    labs, readings = catalog("labs"), catalog("readings")
    with ThreadPoolExecutor(max_workers=6) as pool:
        labs = list(pool.map(lab,labs))
        readings = list(pool.map(reading,readings))
    snapshot = {"labs":labs,"readings":readings,"license":READING_LICENSE,"setup":SETUP}
    Path("course.json").write_text(json.dumps(snapshot,ensure_ascii=False,separators=(",",":")) + "\n",encoding="utf-8")
    print(f"{len(labs)} labs with {sum(len(x['zips']) for x in labs)} download links, "
          f"{sum(x['html'] is not None for x in readings)}/{len(readings)} licensed readings mirrored")

if __name__ == "__main__":
    main()
