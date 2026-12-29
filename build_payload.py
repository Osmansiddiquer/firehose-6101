"""Create private server bundle chunks from the verified native-rendered Worker assets."""
from pathlib import Path
import json, re, base64, gzip, io, sys, zipfile
ROOT=Path(__file__).resolve().parent
W=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.parent/"firehose-6101"
pages=json.loads((W/"native/pages.json").read_text())
assets=json.loads((W/"native/assets.json").read_text())
from practice_controls import restore
practice_assets={}
practice_patches=restore(pages,practice_assets,json.loads((ROOT/"practice-controls.json").read_text()),json.loads((ROOT/"practice-keys.json").read_text()))
from lab_content import prepare
original_course=json.loads((W/"course.json").read_text())
lab_patches,lab_assets,downloads=prepare(original_course)
practice_assets.update(lab_assets)
practice_b64=base64.b64encode(gzip.compress(json.dumps({"patches":practice_patches,"assets":practice_assets,"labs":lab_patches,"downloads":downloads},ensure_ascii=False,separators=(",",":")).encode(),compresslevel=9,mtime=0)).decode()
(ROOT/"lib/practice-data.mjs").write_text('import {gunzipSync} from "node:zlib";\nexport default JSON.parse(gunzipSync(Buffer.from('+json.dumps(practice_b64)+', "base64")).toString("utf8"));\n')
course=json.loads((W/"course.json").read_text())
course={"labs":[{"id":v["id"],"title":v["title"]} for v in course["labs"]]}
# Extract already built source ZIP, whose bytes contain only licensed custom source (not credentials or engine binaries).
m=re.search(r'^const SOURCE_ZIP="([A-Za-z0-9+/=]+)";$',(W/"dist/server/index.js").read_text(),re.M)
if not m:raise RuntimeError("Corresponding source zip missing from existing build")
custom=base64.b64decode(m.group(1))
zbytes=io.BytesIO()
with zipfile.ZipFile(zbytes,"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("native-and-worker-corresponding-source.zip",custom)
    for f in ["README.md","LICENSES.md",".gitignore","package.json","package-lock.json","vercel.json","api/firehose.js","lib/app.mjs","lib/blob.mjs","build_payload.py","test/entrypoint.test.mjs","practice_controls.py","practice-controls.json","practice-keys.json","lib/practice.js","lib/practice.css","lab_content.py","labs1.json","labs2.json","labs3.json","lib/browser-editor.js","lib/browser-frame.js","lib/zip-starter.js","lib/firehose_check.py","lib/lab-download.mjs"]:
        if (ROOT/f).is_file():z.write(ROOT/f,f)
payload={"COURSE":course,"PAGES":pages,"ASSETS":assets,"SOURCE_ZIP":base64.b64encode(zbytes.getvalue()).decode()}
code=base64.b64encode(gzip.compress(json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode(),compresslevel=9)).decode()
lib=ROOT/"lib"
for p in lib.glob("part-*.mjs"):p.unlink()
names=[]
for i,start in enumerate(range(0,len(code),180000)):
    name=f"part-{i:02d}.mjs";names.append(name)
    (lib/name).write_text("export default "+json.dumps(code[start:start+180000])+";\n")
header='import {gunzipSync} from "node:zlib";\n'
header+='\n'.join(f'import p{i} from "./{name}";' for i,name in enumerate(names))
header+='\nconst data=JSON.parse(gunzipSync(Buffer.from(['+','.join('p'+str(i) for i in range(len(names)))+'].join(""),"base64")).toString("utf8"));\n'
header+='export const {COURSE,PAGES,ASSETS,SOURCE_ZIP}=data;\n'
(lib/"data.mjs").write_text(header)
print("Payload:",len(code),"base64 chars in",len(names),"modules, compressed source zip:",len(zbytes.getvalue()),"bytes.")
