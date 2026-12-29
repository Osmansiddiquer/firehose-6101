"""Generate corresponding source ZIP without secrets, generated files, or student data."""
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parent
FILES=["app.py","native_config.py","build_course.py","course.json","firehose_check.py","firehose_efficiency.py",
       "Dockerfile",".dockerignore","entrypoint.sh","requirements.txt","build_source.py","README.md","LICENSES.md"]
DIRS=["catsoop-src","assets","tests"]
with zipfile.ZipFile(ROOT/"firehose-source.zip","w",zipfile.ZIP_DEFLATED,compresslevel=5) as out:
    for f in FILES:
        p=ROOT/f
        out.write(p,p.relative_to(ROOT))
    for d in DIRS:
        for p in sorted((ROOT/d).rglob("*")):
            rel=p.relative_to(ROOT)
            if p.is_file() and not p.is_symlink() and not any(x in {".git","__pycache__",".venv"} for x in rel.parts) and p.suffix not in {".pyc",".pyo"}:
                out.write(p,rel)
