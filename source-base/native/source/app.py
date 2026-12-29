"""Native CAT-SOOP WSGI with a separate invite/session + test-report service."""
from __future__ import annotations
import base64
from contextlib import contextmanager
import hashlib
import hmac
import html
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time
from urllib.parse import parse_qs, urlsplit
import uuid

ROOT = Path(__file__).resolve().parent
COURSE = json.loads((ROOT / "course.json").read_text())
LABS = {r["id"]: r["title"] for r in COURSE["labs"]}
READINGS = {r["id"] for r in COURSE["readings"]}
DATA = Path(os.environ.get("FIREHOSE_DATA_PATH", str(ROOT / "data"))).absolute()
_ORIGIN = os.environ.get("FIREHOSE_PUBLIC_ORIGIN") or (
    "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"] if os.environ.get("RAILWAY_PUBLIC_DOMAIN") else ""
)
u = urlsplit(_ORIGIN)
if (not u.hostname or u.username or u.password or u.path not in {"", "/"} or u.query or u.fragment
    or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in {"localhost", "127.0.0.1", "::1"}))):
    raise RuntimeError("Set FIREHOSE_PUBLIC_ORIGIN to the external HTTPS origin, or local HTTP origin for testing.")
ORIGIN = _ORIGIN.rstrip("/")
INVITE = os.environ.get("FIREHOSE_INVITE_CODE", "")
SIGNING_KEY = os.environ.get("FIREHOSE_SESSION_SIGNING_KEY", "").encode("utf-8")
if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", INVITE) or len(SIGNING_KEY) < 32 or SIGNING_KEY == INVITE.encode():
    raise RuntimeError("Configure a randomly generated invite code and an independent session signing key.")
SECURE = u.scheme == "https"
COOKIE = "__Host-firehose" if SECURE else "firehose_dev"
SESSION_SECONDS = 30 * 24 * 60 * 60
MAX_REPORT = 110_000
LOCAL_TEST_RATIO = float(os.environ.get("FIREHOSE_LOCAL_TEST_RATIO","1"))
if not 0 <= LOCAL_TEST_RATIO <= 1:
    raise RuntimeError("FIREHOSE_LOCAL_TEST_RATIO must be between 0 and 1.")
OUTCOMES = ("passed", "failed", "skipped", "xfailed", "error")
STUDENT_ID = re.compile(r"[0-9a-f]{32}\Z")
RUN_ID = re.compile(r"[0-9a-f]{32}\Z")
STATIC = re.compile(r"/_static/(?:_base/|_handler/default/)[\w./@+-]+\Z")
HEADERS = [
    ("Cache-Control", "private, no-store"), ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"), ("X-Robots-Tag", "noindex, nofollow"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("Content-Security-Policy",
     "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
     "img-src 'self' data: https://py.mit.edu; media-src 'self' https://py.mit.edu; "
     "font-src 'self' data:; frame-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"),
]
if SECURE:
    HEADERS.append(("Strict-Transport-Security", "max-age=15552000"))
ROUTES = {"/fall26", "/fall26/labs", "/fall26/readings", "/fall26/progress"}
ROUTES.update("/fall26/labs/" + slug for slug in LABS)
ROUTES.update("/fall26/readings/" + slug for slug in READINGS)
DB_PATH = DATA / "firehose.sqlite3"
os.umask(0o077)
DATA.mkdir(parents=True, exist_ok=True)
course_link = DATA / "courses"
if not course_link.exists():
    course_link.symlink_to(ROOT / "courses", target_is_directory=True)
if course_link.resolve() != (ROOT / "courses").resolve() or not (course_link / "fall26/content.xml").is_file():
    raise RuntimeError("Build the supplied course with python build_course.py before launching.")

os.environ["CATSOOP_CONFIG"] = str(ROOT / "native_config.py")
os.environ["FIREHOSE_ORIGIN"] = ORIGIN
os.environ["FIREHOSE_DATA_PATH"] = str(DATA)
sys.path.insert(0, str(ROOT / "catsoop-src"))
from catsoop.wsgi import application as catsoop_wsgi  # noqa: E402

@contextmanager
def database():
    db = sqlite3.connect(DB_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

with database() as db:
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, student TEXT NOT NULL, lab TEXT NOT NULL,
            created INTEGER NOT NULL, report TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS runs_student_created ON runs(student, created DESC, id DESC);
        CREATE TABLE IF NOT EXISTS invite_attempts(window INTEGER PRIMARY KEY, failures INTEGER NOT NULL);
    """)

def tag(data):
    return base64.urlsafe_b64encode(hmac.digest(SIGNING_KEY, data.encode(), "sha256")).decode().rstrip("=")

# Binding grants to a non-public invite tag invalidates course access on rotation;
# independently signed recovery keys survive invite changes without sharing progress.
INVITE_TAG = tag("invite:" + INVITE)

def signed_cookie(student, now=None):
    exp = (int(time.time()) if now is None else now) + SESSION_SECONDS
    body = f"{student}.{exp}"
    return body + "." + tag("cookie:" + INVITE_TAG + ":" + body)

def student_for_cookie(env, now=None):
    raw = env.get("HTTP_COOKIE", "")
    if len(raw) > 8192:
        return None
    cookies = [part.partition("=")[2] for part in raw.split(";") if part.strip().partition("=")[0] == COOKIE]
    if len(cookies) != 1:
        return None
    pieces = cookies[0].split(".")
    if len(pieces) != 3:
        return None
    student, exp, mac = pieces
    if not STUDENT_ID.fullmatch(student) or not re.fullmatch(r"\d{1,12}", exp) or not re.fullmatch(r"[\w-]{43}", mac, re.ASCII):
        return None
    if int(exp) <= (int(time.time()) if now is None else now):
        return None
    if hmac.compare_digest(mac, tag("cookie:" + INVITE_TAG + ":" + student + "." + exp)):
        return student
    return None

def recovery_for(student):
    return student + "." + tag("recovery:" + student)

def recover(key):
    pieces = key.split(".")
    if len(pieces) == 2 and STUDENT_ID.fullmatch(pieces[0]) and re.fullmatch(r"[\w-]{43}", pieces[1], re.ASCII):
        if hmac.compare_digest(key, recovery_for(pieces[0])):
            return pieces[0]
    return None

def cookie_header(value, age):
    return ("Set-Cookie", f"{COOKIE}={value}; Max-Age={age}; Path=/; HttpOnly; SameSite=Lax" + ("; Secure" if SECURE else ""))

def output(start, status, body, mime="text/html; charset=utf-8", extra=(), head=False):
    if isinstance(body, str):
        body = body.encode("utf-8")
    start(status,[*HEADERS, ("Content-Type",mime), ("Content-Length",str(len(body))), *extra])
    return [] if head else [body]

def joutput(start, status, body):
    return output(start,status,json.dumps(body,separators=(",",":"),allow_nan=False),
                  "application/json; charset=utf-8")

def redirect(start, target, headers=()):
    return output(start,"303 See Other","",extra=[("Location",target),*headers])

def clean_next(path):
    return path if path in ROUTES else "/fall26"

def gate(start, path, error="", status="200 OK", head=False):
    esc=html.escape
    return output(start,status,f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>6.101 · Firehose OCW</title>
    <style>body{{margin:0;font:16px system-ui,sans-serif;color:#202020}}header{{background:#0350ba;color:white;padding:.9rem 1.3rem;font-size:1.25rem}}main{{max-width:39rem;margin:2rem auto;padding:0 1rem}}label{{display:block;margin:1rem 0}}input{{display:block;padding:.5rem;font:inherit;width:min(95%,25rem)}}button{{font:inherit;padding:.45rem 1rem}}small{{color:#454545}}.error{{color:#a41621}}</style>
    </head><body><header>Firehose OCW · 6.101</header><main><h1>Firehose OCW</h1><p>Enter the invitation code to open the course. No external account is needed.</p>
    <p class="error" role="status">{esc(error)}</p><form method="post" action="/enter">
    <input type="hidden" name="next" value="{esc(clean_next(path),quote=True)}">
    <label>Invitation code <input type="password" name="code" maxlength="128" required autocomplete="off"></label>
    <details><summary>Recover existing progress</summary><label>Recovery key <input type="password" name="recovery" maxlength="76" autocomplete="off"></label></details>
    <p><button>Enter course</button></p></form>
    <p><small>Independent self-study community.</small></p></main></body></html>""",head=head)

def read_body(env, limit):
    raw=env.get("CONTENT_LENGTH","")
    if not re.fullmatch(r"[0-9]{1,7}", raw):
        return None
    size=int(raw)
    if size>limit:
        return None
    return env["wsgi.input"].read(size)

def same_origin(env):
    return env.get("HTTP_ORIGIN") == ORIGIN

def invite_bad_attempt():
    window=int(time.time())//600
    with database() as db:
        db.execute("DELETE FROM invite_attempts WHERE window<?",(window-1,))
        db.execute("INSERT INTO invite_attempts(window,failures) VALUES(?,1) "
                   "ON CONFLICT(window) DO UPDATE SET failures=MIN(1000,failures+1)",(window,))
        n=db.execute("SELECT failures FROM invite_attempts WHERE window=?",(window,)).fetchone()[0]
        return n>=200

def enter(env,start):
    if not same_origin(env):
        return gate(start,"/fall26","Open the invitation form on this site and try again.","403 Forbidden")
    if env.get("CONTENT_TYPE","").split(";",1)[0] != "application/x-www-form-urlencoded":
        return gate(start,"/fall26","Use the invitation form.","415 Unsupported Media Type")
    payload=read_body(env,1500)
    if payload is None:
        return gate(start,"/fall26","The form is too large.","413 Payload Too Large")
    try:
        f=parse_qs(payload.decode("utf-8"), keep_blank_values=True,max_num_fields=5)
        if any(len(x)!=1 for x in f.values()):
            raise ValueError
    except (ValueError,UnicodeError):
        return gate(start,"/fall26","That invitation form could not be read.","400 Bad Request")
    path=clean_next(f.get("next",["/fall26"])[0]); code=f.get("code",[""])[0].strip()
    # Compare fixed-size digests. The shared invitation is randomly generated;
    # a valid member can still enter if outside traffic saturates the failure counter.
    if not hmac.compare_digest(hashlib.sha256(code.encode()).digest(),hashlib.sha256(INVITE.encode()).digest()):
        if invite_bad_attempt():
            return gate(start,path,"Too many attempts. Try again in a few minutes.","429 Too Many Requests")
        return gate(start,path,"That invitation code is not correct.","403 Forbidden")
    key=f.get("recovery",[""])[0].strip()
    sid=recover(key) if key else (student_for_cookie(env) or secrets.token_hex(16))
    if sid is None:
        return gate(start,path,"That recovery key is not valid.","400 Bad Request")
    return redirect(start,path,[cookie_header(signed_cookie(sid),SESSION_SECONDS)])

def number(v,hi):
    return type(v) in {int,float} and 0<=v<=hi and math.isfinite(v)
def integer(v,hi):
    return type(v) is int and 0<=v<=hi
def safe_text(v,n):
    return isinstance(v,str) and 0<len(v)<=n and not any(ord(x)<32 or ord(x)==127 or 0xd800<=ord(x)<=0xdfff for x in v)

def normal_report(r):
    # Keep approved summary fields only. Never store source code or arbitrary metadata.
    if not isinstance(r,dict) or r.get("version")!=1 or isinstance(r.get("version"),bool):
        return None
    lab=r.get("lab")
    digest=r.get("suite_sha256")
    if not isinstance(lab,str) or lab not in LABS or not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
        return None
    if not safe_text(r.get("python"),24) or not number(r.get("duration_ms"),86_400_000):
        return None
    bounds={"exit_code":10,"collection_errors":2000,"deselected":5000}
    if any(not integer(r.get(k),v) for k,v in bounds.items()):
        return None
    counts=r.get("counts")
    tests=r.get("tests")
    profile=r.get("profile")
    if not isinstance(counts,dict) or any(not integer(counts.get(k),10_000) for k in OUTCOMES) or not isinstance(tests,list) or not isinstance(profile,list) or len(tests)>200 or len(profile)>35:
        return None
    counts={k:counts[k] for k in OUTCOMES}
    seen=set()
    by_outcome={k:0 for k in OUTCOMES}
    safe_tests=[]
    for t in tests:
        if not isinstance(t,dict) or not safe_text(t.get("name"),260) or t["name"] in seen or t.get("outcome") not in OUTCOMES or not number(t.get("ms"),86_400_000):
            return None
        seen.add(t["name"]); by_outcome[t["outcome"]]+=1
        safe_tests.append({k:t[k] for k in ("name","outcome","ms")})
    if len(tests)!=min(sum(counts.values()),200) or any(by_outcome[k]>counts[k] for k in OUTCOMES):
        return None
    safe_profile=[]
    for t in profile:
        if not isinstance(t,dict) or not safe_text(t.get("name"),120) or not safe_text(t.get("file"),120): return None
        p=t["file"]
        if p.startswith("/") or "\\" in p or ".." in p.split("/") or not integer(t.get("line"),10**8) or not integer(t.get("calls"),10**10) or any(not number(t.get(k),86_400_000) for k in ("self_ms","total_ms")):
            return None
        safe_profile.append({k:t[k] for k in ("name","file","line","calls","self_ms","total_ms")})
    normalized = {**{k:r[k] for k in ("version","lab","python","suite_sha256","duration_ms",*bounds)},
            "counts":counts,"tests":safe_tests,"profile":safe_profile}
    if "split" in r:
        split=r["split"]
        if not isinstance(split,dict) or not number(split.get("ratio"),1) or any(not integer(split.get(k),10_000) for k in ("collected","selected","remaining")):
            return None
        if split["selected"]+split["remaining"] != split["collected"] or split["selected"] != math.ceil(split["ratio"]*split["collected"]) or type(split.get("local_gate")) is not bool:
            return None
        expected=("pending_configuration" if split["local_gate"] else "blocked_by_local") if split["remaining"] else "not_needed"
        if split.get("remote_status")!=expected: return None
        normalized["split"]={k:split[k] for k in ("ratio","collected","selected","remaining","local_gate","remote_status")}
    if "efficiency" in r:
        rules=r["efficiency"]
        if not isinstance(rules,list) or len(rules)>5:return None
        safe_rules=[]
        for rule in rules:
            if not isinstance(rule,dict) or not all(safe_text(rule.get(k),200) for k in ("rule","metric","message")) or rule.get("status") not in ("pass","fail","inconclusive") or not number(rule.get("limit"),10000): return None
            observations=rule.get("observations")
            if not isinstance(observations,list) or len(observations)>10 or any(not isinstance(obs,dict) or not integer(obs.get("pixels"),10**8) or not integer(obs.get("opcodes"),10**10) for obs in observations):return None
            clean={k:rule[k] for k in ("rule","metric","message","status","limit")}
            clean["observations"]=[{k:o[k] for k in ("pixels","opcodes")} for o in observations]
            if "growth" in rule:
                if not number(rule["growth"],10**6):return None
                clean["growth"]=rule["growth"]
            safe_rules.append(clean)
        normalized["efficiency"]=safe_rules
    return normalized

def progress_api(env,start,student,path):
    method=env["REQUEST_METHOD"]
    if path=="/api/local-config" and method=="GET":
        return joutput(start,"200 OK",{"localStorageKey":tag("local-workspace:"+student),
                "ratio":LOCAL_TEST_RATIO,"remoteConfigured":False})
    if path=="/api/recovery" and method=="GET":
        return joutput(start,"200 OK",{"key":recovery_for(student)})
    if path!="/api/runs":
        return joutput(start,"404 Not Found",{"error":"Not found"})
    if method=="GET":
        try:
            p=parse_qs(env.get("QUERY_STRING",""),max_num_fields=5)
        except ValueError:
            return joutput(start,"400 Bad Request",{"error":"Invalid query"})
        lab=p.get("lab",[None])[0]
        if lab is not None and lab not in LABS:
            return joutput(start,"400 Bad Request",{"error":"Unknown lab"})
        with database() as db:
            if lab:
                rows=db.execute("SELECT id,lab,created,report FROM runs WHERE student=? AND lab=? "
                                "ORDER BY created DESC,id DESC LIMIT 10",(student,lab)).fetchall()
            else:
                rows=db.execute("SELECT id,lab,created,report FROM runs WHERE student=? "
                                "ORDER BY created DESC,id DESC LIMIT 100",(student,)).fetchall()
        result=[]
        for row in rows:
            report=json.loads(row["report"])
            if not lab: report={k:report[k] for k in ("counts","exit_code","deselected","collection_errors","split","efficiency") if k in report}
            result.append({"id":row["id"],"lab":row["lab"],"title":LABS[row["lab"]],"time":row["created"],"report":report})
        return joutput(start,"200 OK",{"runs":result})
    if method not in {"POST","DELETE"}:
        return joutput(start,"405 Method Not Allowed",{"error":"Method not allowed"})
    if not same_origin(env):
        return joutput(start,"403 Forbidden",{"error":"Cross-origin writes are not allowed"})
    if method=="DELETE":
        query=env.get("QUERY_STRING","")
        if not re.fullmatch(r"id=[0-9a-f]{32}",query):
            return joutput(start,"400 Bad Request",{"error":"Invalid report ID"})
        with database() as db:
            db.execute("DELETE FROM runs WHERE student=? AND id=?",(student,query[3:]))
        return joutput(start,"200 OK",{"deleted":True})
    if env.get("CONTENT_TYPE","").split(";",1)[0]!="application/json":
        return joutput(start,"415 Unsupported Media Type",{"error":"Expected a JSON result file"})
    payload=read_body(env,MAX_REPORT)
    if payload is None:
        return joutput(start,"413 Payload Too Large",{"error":"Report exceeds 110 KB"})
    try:
        report=normal_report(json.loads(payload))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        report=None
    if report is None:
        return joutput(start,"400 Bad Request",{"error":"Invalid report. Rerun the Firehose test script."})
    created=time.time_ns()//1_000_000; rid=uuid.uuid4().hex
    with database() as db:
        db.execute("INSERT INTO runs VALUES (?,?,?,?,?)",(rid,student,report["lab"],created,json.dumps(report,separators=(",",":"))))
        db.execute("DELETE FROM runs WHERE student=? AND id IN (SELECT id FROM runs WHERE student=? "
                   "ORDER BY created DESC,id DESC LIMIT -1 OFFSET 100)",(student,student))
    return joutput(start,"201 Created",{"id":rid,"lab":report["lab"],"time":created})

def file_response(env,start,path,mime,download=None):
    if not path.is_file():
        return output(start,"404 Not Found","Not found",mime="text/plain")
    headers=[("Content-Disposition",f'attachment; filename="{download}"')] if download else []
    if env["REQUEST_METHOD"]=="HEAD":
        start("200 OK", [*HEADERS,("Content-Type",mime),("Content-Length",str(path.stat().st_size)),*headers])
        return []
    return output(start,"200 OK",path.read_bytes(),mime,headers)

def application(env,start):
    method=env["REQUEST_METHOD"]
    path=env.get("PATH_INFO","/").rstrip("/") or "/"
    if method in {"GET","HEAD"} and path=="/healthz":
        return output(start,"200 OK","ok\n","text/plain; charset=utf-8",head=method=="HEAD")
    if method=="POST" and path=="/enter": return enter(env,start)
    sid=student_for_cookie(env)
    if not sid:
        if path.startswith("/api/"):
            return joutput(start,"401 Unauthorized",{"error":"Invite session expired; re-enter your code"})
        if method in {"GET","HEAD"}:
            return gate(start,clean_next(path),head=method=="HEAD")
        return output(start,"403 Forbidden","Invite required","text/plain")
    if method=="POST" and path=="/exit":
        if not same_origin(env): return output(start,"403 Forbidden","Forbidden","text/plain")
        return redirect(start,"/",[cookie_header("",0)])
    if path.startswith("/api/"): return progress_api(env,start,sid,path)
    if method not in {"GET","HEAD"}: return output(start,"405 Method Not Allowed","Method not allowed","text/plain")
    if path=="/": return redirect(start,"/fall26")
    if path in {"/assets/progress.js","/assets/browser.js"}:
        return file_response(env,start,ROOT/"assets"/path.rsplit("/",1)[-1],"text/javascript; charset=utf-8")
    if path=="/isolated-runner":
        payload = ("<!doctype html><meta charset=utf-8><script>" +
                   (ROOT/"assets"/"browser-frame.js").read_text() + "</script>").encode()
        isolated_csp = ("sandbox allow-scripts; default-src 'none'; frame-ancestors 'self'; "
                        "script-src 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.jsdelivr.net blob:; "
                        "worker-src blob:; connect-src https://cdn.jsdelivr.net; base-uri 'none'; form-action 'none'")
        hdr=[(n,v) for n,v in HEADERS if n.lower()!="content-security-policy"]
        start("200 OK", [*hdr,("Content-Security-Policy",isolated_csp),("Content-Type","text/html; charset=utf-8"),
                         ("Content-Length",str(len(payload)))])
        return [] if method=="HEAD" else [payload]
    if path=="/firehose-efficiency.py":
        return file_response(env,start,ROOT/"firehose_efficiency.py","text/plain; charset=utf-8","firehose_efficiency.py")
    if path=="/firehose-check.py":
        return file_response(env,start,ROOT/"firehose_check.py","text/plain; charset=utf-8","firehose_check.py")
    if path=="/firehose-source.zip":
        return file_response(env,start,ROOT/"firehose-source.zip","application/zip","firehose-source.zip")
    if path in {"/_util/source.zip","/_util/jslicense.html"}:
        return redirect(start,"/firehose-source.zip" if path.endswith(".zip") else "https://py.mit.edu/_util/jslicense.html")
    if not (path in ROUTES or path=="/_util/license" or (STATIC.fullmatch(path) and all(s not in {".",".."} for s in path.split("/")))):
        return output(start,"404 Not Found","Not found","text/plain")
    inner=dict(env, PATH_INFO=path, QUERY_STRING="", HTTP_COOKIE="",
               session_id=hmac.digest(SIGNING_KEY,("native-session:"+sid).encode(),"sha256").hex()[:32])
    def inner_start(status, headers, exc_info=None):
        # Ignore engine cookies: this course never uses CAT-SOOP login.
        from_engine=[(n,v) for n,v in headers if n.lower() not in {k.lower() for k,_ in HEADERS}|{"set-cookie"}]
        return start(status,[*from_engine,*HEADERS],exc_info)
    return catsoop_wsgi(inner,inner_start)
