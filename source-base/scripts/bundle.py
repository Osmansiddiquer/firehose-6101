from pathlib import Path
import base64, io, json, zipfile, gzip
ROOT=Path(__file__).resolve().parents[1]
def text(path):return (ROOT/path).read_text(encoding="utf-8")
pages=json.loads(text("native/pages.json"))
assets=json.loads(text("native/assets.json"))
raw=json.loads(text("course.json"))
data={"labs":[{"id":x["id"],"title":x["title"]} for x in raw["labs"]]}
source=io.BytesIO()
with zipfile.ZipFile(source,"w",zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    for f in ["README.md","worker/index.js","drizzle/0000_progress.sql","scripts/render_native.py","scripts/bundle.py","scripts/build.sh","scripts/import_course.py","package.json","course.json","test/backend.test.mjs"]:
        z.write(ROOT/f,f)
    for f in (ROOT/"native/source").rglob("*"):
        if f.is_file() and f.suffix not in {".pyc",".pyo"} and "__pycache__" not in f.parts and f.name!="course.json":
            z.write(f,str(f.relative_to(ROOT)))
code="".join("const "+key+"="+json.dumps(value,ensure_ascii=False,separators=(",",":"))+";\n" for key,value in [("COURSE",data),("PAGES",pages),("ASSETS",assets),("SOURCE_ZIP",base64.b64encode(source.getvalue()).decode())])
code+=text("worker/index.js")
out=ROOT/"dist/server/index.js"
out.write_text(code,encoding="utf-8")
print(f"Worker bundle: {len(code.encode()):,} bytes; gzip {len(gzip.compress(code.encode())):,} bytes; corresponding custom source ZIP: {len(source.getvalue()):,} bytes")
if len(gzip.compress(code.encode()))>3_000_000: raise RuntimeError("Worker gzip exceeds conservative size limit")
