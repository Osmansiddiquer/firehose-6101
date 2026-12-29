"""Rebuild the native import JSON from editable CC BY-SA reading HTML."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
course=json.loads((ROOT/"course-meta.json").read_text(encoding="utf-8"))
for reading in course["readings"]:
    page=ROOT/"readings"/(reading["id"]+".html")
    if page.exists():
        reading["html"]=page.read_text(encoding="utf-8")
(ROOT/"course.json").write_text(json.dumps(course,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
