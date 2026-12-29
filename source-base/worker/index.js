/* Native CAT-SOOP output, served with anonymous invitation sessions on a Worker.
 * All reports are student self-reported; this server never executes student Python. */
const labsById = new Map(COURSE.labs.map(x=>[x.id,x]));
const MAX_BYTES=110000;
const OUTCOMES=["passed","failed","skipped","xfailed","error"];
const SESSION_SECONDS=30*24*60*60;
const CSP="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://py.mit.edu; media-src 'self' https://py.mit.edu; font-src 'self' data:; frame-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'";
const ISOLATED_CSP="sandbox allow-scripts; default-src 'none'; frame-ancestors 'self'; script-src 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.jsdelivr.net blob:; worker-src blob:; connect-src https://cdn.jsdelivr.net; base-uri 'none'; form-action 'none'";
const safe=x=>String(x).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const response=(body,type,status=200,extra={})=>new Response(body,{status,headers:{
 "content-type":type,"content-security-policy":CSP,"x-content-type-options":"nosniff","referrer-policy":"no-referrer",
 "permissions-policy":"camera=(),microphone=(),geolocation=()","x-robots-tag":"noindex, nofollow","cache-control":"private, no-store",...extra}});
const json=(v,s=200)=>response(JSON.stringify(v),"application/json; charset=utf-8",s);
const encoder=new TextEncoder();
const rand=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,"0")).join("");
const b64url=b=>btoa(String.fromCharCode(...b)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const constant=(a,b)=>{if(typeof a!=="string"||typeof b!=="string")return false;let v=a.length^b.length;for(let i=0;i<Math.max(a.length,b.length);i++)v|=(a.charCodeAt(i)||0)^(b.charCodeAt(i)||0);return !v;};
const cookieName=url=>url.protocol==="https:"?"__Host-firehose":"firehose_dev";
async function authConfig(env){
 const invite=env.FIREHOSE_INVITE_CODE,key=env.FIREHOSE_SESSION_SIGNING_KEY,ratio=Number(env.FIREHOSE_LOCAL_TEST_RATIO??"1");
 if(typeof invite!=="string"||!/^[A-Za-z0-9_-]{16,128}$/.test(invite)||typeof key!=="string"||key.length<32||key===invite||!Number.isFinite(ratio)||ratio<0||ratio>1)return null;
 const k=await crypto.subtle.importKey("raw",encoder.encode(key),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
 const tag=async x=>b64url(new Uint8Array(await crypto.subtle.sign("HMAC",k,encoder.encode(x))));
 return {ratio,tag,inviteTag:await tag("invite:"+invite)};
}
async function who(req,auth,url){
 const raw=req.headers.get("cookie")||"";
 if(raw.length>8192)return null;
 let cookies=raw.split(";").map(s=>s.trim()).filter(x=>x.startsWith(cookieName(url)+"="));
 if(cookies.length!==1)return null;
 const value=cookies[0].split("=")[1]||"";
 const m=/^([a-f0-9]{32})\.(\d{1,12})\.([A-Za-z0-9_-]{43})$/.exec(value);
 if(!m||Number(m[2])<=Math.floor(Date.now()/1000))return null;
 return constant(m[3],await auth.tag("cookie:"+auth.inviteTag+":"+m[1]+"."+m[2]))?m[1]:null;
}
const cleanNext=x=>typeof x==="string"&&Object.hasOwn(PAGES,x)&&x.startsWith("/fall26")?x:"/fall26";
const gate=(path,message="",status=200,head=false)=>response(head?null:'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Firehose OCW · 6.101</title><style>body{margin:0;font:16px system-ui,sans-serif;color:#202020}header{background:#0350ba;color:white;padding:.9rem 1.3rem;font-size:1.25rem}main{max-width:39rem;margin:2rem auto;padding:0 1rem}label{display:block;margin:1rem 0}input{display:block;padding:.5rem;font:inherit;width:min(95%,25rem)}button{font:inherit;padding:.45rem 1rem}.error{color:#a41621}</style></head><body><header>Firehose OCW · 6.101</header><main><h1>Firehose OCW</h1><p>Enter the invitation code to open the course. No external account is required.</p><p class="error" role="status">'+safe(message)+'</p><form method="post" action="/enter"><input type="hidden" name="next" value="'+safe(cleanNext(path))+'"><label>Invitation code <input type="password" name="code" maxlength="128" required autocomplete="off"></label><details><summary>Recover existing progress</summary><label>Recovery key <input type="password" name="recovery" maxlength="76" autocomplete="off"></label></details><p><button>Enter course</button></p></form><p><small>Independent self-study community.</small></p></main></body></html>',"text/html; charset=utf-8",status);
const redirect=(target,extra={})=>response(null,"text/plain; charset=utf-8",303,{location:target,...extra});
async function enter(req,auth,url){
 if(req.headers.get("origin")!==url.origin)return gate("/fall26","Open the invitation form on this site and try again.",403);
 if(!/^application\/x-www-form-urlencoded(?:;|$)/i.test(req.headers.get("content-type")||""))return gate("/fall26","Use the invitation form.",415);
 let input=""; const reader=req.body?.getReader();if(!reader)return gate("/fall26","Use the invitation form.",400);
 try{let total=0;const chunks=[];while(true){const {done,value}=await reader.read();if(done)break;if((total+=value.byteLength)>1500){await reader.cancel();return gate("/fall26","Form too large.",413);}chunks.push(value);}
 const bytes=new Uint8Array(total);let pos=0;for(const c of chunks){bytes.set(c,pos);pos+=c.byteLength}input=new TextDecoder().decode(bytes);}catch{return gate("/fall26","Invalid form.",400);}
 const f=new URLSearchParams(input),next=cleanNext(f.get("next"));
 if(["code","recovery","next"].some(k=>f.getAll(k).length>1))return gate(next,"Invalid form.",400);
 if(!constant(auth.inviteTag,await auth.tag("invite:"+(f.get("code")||"").trim())))return gate(next,"That invitation code is not correct.",403);
 const recovery=(f.get("recovery")||"").trim();let id;
 if(recovery){
 const m=/^([a-f0-9]{32})\.([A-Za-z0-9_-]{43})$/.exec(recovery);
 if(!m||!constant(m[2],await auth.tag("recovery:"+m[1])))return gate(next,"That recovery key is not valid.",400);
 id=m[1];
 }else{id=await who(req,auth,url)||rand();}
 const exp=Math.floor(Date.now()/1000)+SESSION_SECONDS, payload=id+"."+exp;
 const val=payload+"."+await auth.tag("cookie:"+auth.inviteTag+":"+payload);
 return redirect(next,{"set-cookie":cookieName(url)+"="+val+"; Max-Age="+SESSION_SECONDS+"; Path=/; HttpOnly; SameSite=Lax"+(url.protocol==="https:"?"; Secure":"")});
}

const bounded = (v,n)=>typeof v==="string" && v.length<=n && !/[\u0000-\u001f\u007f]/.test(v);
const int = (n,max)=> Number.isSafeInteger(n) && n>=0 && n<=max;
const num = (n,max)=> Number.isFinite(n) && n>=0 && n<=max;
function validatedReport(r,lab) {
  if (!r || typeof r!=="object" || r.version!==1 || r.lab!==lab || !labsById.has(lab) ||
      !bounded(r.python,24) || !/^[0-9a-f]{64}$/.test(r.suite_sha256||"") ||
      !int(r.exit_code,10) || !int(r.collection_errors,2000) || !int(r.deselected,5000) ||
      !num(r.duration_ms,86400000) || !r.counts || !Array.isArray(r.tests) ||
      !Array.isArray(r.profile) || r.tests.length>200 || r.profile.length>35) return null;
  const counts = Object.fromEntries(OUTCOMES.map(k=>[k,r.counts[k]]));
  if (Object.values(counts).some(x=>!int(x,10000))) return null;
  const total=Object.values(counts).reduce((a,b)=>a+b,0);
  const names=new Set();
  const reported=Object.fromEntries(OUTCOMES.map(x=>[x,0]));
  const tests=[];
  for (const t of r.tests) {
    if (!t || !bounded(t.name,260) || !OUTCOMES.includes(t.outcome) || !num(t.ms,86400000) || names.has(t.name)) return null;
    names.add(t.name); reported[t.outcome]++; tests.push({name:t.name,outcome:t.outcome,ms:t.ms});
  }
  if (tests.length!==Math.min(total,200) || OUTCOMES.some(k=>reported[k]>counts[k])) return null;
  const profile=[];
  for (const t of r.profile) {
    if (!t || !bounded(t.file,120) || t.file.startsWith("/") || t.file.includes("\\") || t.file.split("/").includes("..") ||
        !bounded(t.name,120) || !int(t.line,1e8) || !int(t.calls,1e10) ||
        !num(t.self_ms,86400000) || !num(t.total_ms,86400000)) return null;
    profile.push({file:t.file,line:t.line,name:t.name,calls:t.calls,self_ms:t.self_ms,total_ms:t.total_ms});
  }
  const clean={version:1,lab,python:r.python,suite_sha256:r.suite_sha256,exit_code:r.exit_code,
    collection_errors:r.collection_errors,deselected:r.deselected,duration_ms:r.duration_ms,counts,tests,profile};
  if(r.split!==undefined){const x=r.split;
    if(!x||!num(x.ratio,1)||![x.collected,x.selected,x.remaining].every(n=>int(n,10000))||
       x.selected+x.remaining!==x.collected||x.selected!==Math.ceil(x.ratio*x.collected)||typeof x.local_gate!=="boolean")return null;
    const expected=x.remaining?(x.local_gate?"pending_configuration":"blocked_by_local"):"not_needed";
    if(x.remote_status!==expected)return null;
    clean.split={ratio:x.ratio,collected:x.collected,selected:x.selected,remaining:x.remaining,local_gate:x.local_gate,remote_status:expected};
  }
  if(r.efficiency!==undefined){
    if(!Array.isArray(r.efficiency)||r.efficiency.length>5)return null;
    const safeRules=[];
    for(const x of r.efficiency){
      if(!x||![x.rule,x.metric,x.message].every(v=>bounded(v,200))||!["pass","fail","inconclusive"].includes(x.status)||!num(x.limit,10000)||
         !Array.isArray(x.observations)||x.observations.length>10||x.observations.some(o=>!o||!int(o.pixels,1e8)||!int(o.opcodes,1e10)))return null;
      const item={rule:x.rule,metric:x.metric,message:x.message,status:x.status,limit:x.limit,observations:x.observations.map(o=>({pixels:o.pixels,opcodes:o.opcodes}))};
      if(x.growth!==undefined){if(!num(x.growth,1e6))return null;item.growth=x.growth;}
      safeRules.push(item);
    }
    clean.efficiency=safeRules;
  }
  return clean;
}
async function body(request) {
  if (!/^application\/json(?:;|$)/i.test(request.headers.get("content-type")||"") ||
      Number(request.headers.get("content-length")||0)>MAX_BYTES) return null;
  const reader=request.body?.getReader(); if(!reader)return null;
  const chunks=[]; let size=0;
  try{
    while(true){
      const {done,value}=await reader.read(); if(done)break;
      if((size+=value.byteLength)>MAX_BYTES){await reader.cancel();return null;}
      chunks.push(value);
    }
    const buf=new Uint8Array(size); let offset=0;
    for(const c of chunks){buf.set(c,offset);offset+=c.byteLength;}
    return JSON.parse(new TextDecoder().decode(buf));
  }catch{return null;}
}
async function api(req,env,url,who,auth) {
  if(url.pathname==="/api/local-config"&&req.method==="GET")return json({localStorageKey:await auth.tag("local-workspace:"+who),ratio:auth.ratio,remoteConfigured:false});
  if(url.pathname==="/api/recovery"&&req.method==="GET")return json({key:who+"."+await auth.tag("recovery:"+who)});
  if (url.pathname==="/api/session" && req.method==="GET") return json({signedIn:!!who,cloudEnabled:!!env.DB});
  if (url.pathname!=="/api/runs") return json({error:"Not found."},404);
  const labId=url.searchParams.get("lab");
  if (labId!==null&&!labsById.has(labId)) return json({error:"Unknown lab."},400);
  if (!who) return json({error:"Sign in to sync progress across devices."},401);
  if (!env.DB) return json({error:"Cloud progress is unavailable."},503);
  const db=env.DB;
  if (req.method==="GET") {
    const res=labId
      ?await db.prepare("SELECT id,lab,created_ms,payload FROM progress_runs WHERE user_id=? AND lab=? ORDER BY created_ms DESC LIMIT 10").bind(who,labId).all()
      :await db.prepare("SELECT id,lab,created_ms,json_extract(payload,'$.counts') AS counts,json_extract(payload,'$.exit_code') AS exit_code,json_extract(payload,'$.collection_errors') AS collection_errors,json_extract(payload,'$.deselected') AS deselected, json_extract(payload,'$.split') AS split, json_extract(payload,'$.efficiency') AS efficiency FROM progress_runs WHERE user_id=? ORDER BY created_ms DESC LIMIT 100").bind(who).all();
    return json({runs:res.results.map(row=>({id:row.id,lab:row.lab,title:labsById.get(row.lab)?.title||row.lab,time:row.created_ms,
      report:labId?JSON.parse(row.payload):{counts:JSON.parse(row.counts),exit_code:row.exit_code,
          collection_errors:row.collection_errors,deselected:row.deselected,...(row.split?{split:JSON.parse(row.split)}:{}),...(row.efficiency?{efficiency:JSON.parse(row.efficiency)}:{})}}))});
  }
  if (!["POST","DELETE"].includes(req.method)) return json({error:"Method not allowed."},405);
  if (req.headers.get("origin")!==url.origin) return json({error:"Cross-origin writes are not allowed."},403);
  if (req.method==="DELETE") {
    const runId=url.searchParams.get("id");
    if (!runId||!/^[0-9a-f-]{36}$/.test(runId)) return json({error:"Invalid report ID."},400);
    await db.prepare("DELETE FROM progress_runs WHERE user_id=? AND id=?").bind(who,runId).run();
    return json({deleted:true});
  }
  const candidate=await body(req);
  const report=validatedReport(candidate,candidate?.lab);
  if(!report)return json({error:"Invalid report. Rerun the Firehose test script."},400);
  const now=Date.now();
  const runId=crypto.randomUUID();
  await db.batch([
    db.prepare("INSERT INTO progress_runs (user_id,id,lab,created_ms,payload) VALUES (?,?,?,?,?)").bind(who,runId,report.lab,now,JSON.stringify(report)),
    db.prepare("DELETE FROM progress_runs WHERE user_id=? AND id IN (SELECT id FROM progress_runs WHERE user_id=? ORDER BY created_ms DESC,id DESC LIMIT -1 OFFSET 100)").bind(who,who)
  ]);
  return json({id:runId,lab:report.lab,title:labsById.get(report.lab).title,time:now,report},201);
}
async function route(req,env){
 const url=new URL(req.url),p=url.pathname.replace(/\/+$/,"")||"/", method=req.method;
 if(p==="/healthz"&&["GET","HEAD"].includes(method))return response(method==="HEAD"?null:"ok\n","text/plain");
 const auth=await authConfig(env);
 if(!auth)return response("Firehose needs its invitation settings.","text/plain; charset=utf-8",503);
 if(p==="/enter"&&method==="POST")return enter(req,auth,url);
 const id=await who(req,auth,url);
 if(!id){
  if(p.startsWith("/api/"))return json({error:"Invite session expired; re-enter your code."},401);
  if(["GET","HEAD"].includes(method))return gate(p,"",200,method==="HEAD");
  return response("Invitation required","text/plain",403);
 }
 if(p.startsWith("/api/")){try{return await api(req,env,url,id,auth);}catch{return json({error:"Progress service could not complete that request."},503);}}
 if(!["GET","HEAD"].includes(method))return json({error:"Method not allowed."},405);
 if(p==="/exit")return redirect("/",{"set-cookie":cookieName(url)+"=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"+(url.protocol==="https:"?"; Secure":"")});
 if(p==="/")return redirect("/fall26");
 if(p==="/labs"||p==="/readings"||p==="/progress"||p.startsWith("/labs/")||p.startsWith("/readings/"))return redirect("/fall26"+p);
 if(p==="/isolated-runner")return response(method==="HEAD"?null:'<!doctype html><meta charset=utf-8><script>'+ASSETS["/assets/browser-frame.js"].text+'</script>',"text/html; charset=utf-8",200,{"content-security-policy":ISOLATED_CSP});
 if(p==="/_util/source.zip")return redirect("/firehose-source.zip");
 if(p==="/_util/jslicense.html")return redirect("https://py.mit.edu/_util/jslicense.html");
 if(p==="/firehose-source.zip")return response(method==="HEAD"?null:Uint8Array.from(atob(SOURCE_ZIP),c=>c.charCodeAt(0)),"application/zip",200,{"content-disposition":'attachment; filename="firehose-source.zip"'});
 if(Object.hasOwn(ASSETS,p)){
  const a=ASSETS[p], data=method==="HEAD"?null:a.text??Uint8Array.from(atob(a.b64),c=>c.charCodeAt(0));
  return response(data,a.type,200,p.endsWith(".py")?{"content-disposition":'attachment; filename="'+p.slice(1).replace(/-/g,"_")+'"'}:{});
 }
 if(Object.hasOwn(PAGES,p))return response(method==="HEAD"?null:PAGES[p],"text/html; charset=utf-8");
 return response("Not found","text/plain; charset=utf-8",404);
}
export {validatedReport};
export default {fetch:route};
