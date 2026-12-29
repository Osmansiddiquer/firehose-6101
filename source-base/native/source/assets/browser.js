(() => {
  "use strict";
  const root=document.querySelector("[data-browser-lab]"), history=document.querySelector("[data-browser-history]");
  if(!root&&!history)return;
  const q=(x,p=root)=>p.querySelector(x);
  const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
  const getDB=()=>new Promise((resolve,reject)=>{
    const req=indexedDB.open("firehose-local-v1",1);
    req.onupgradeneeded=()=>{let db=req.result;
      db.createObjectStore("workspaces",{keyPath:"id"});
      let runs=db.createObjectStore("runs",{keyPath:"id"});
      runs.createIndex("owner","owner");runs.createIndex("workspace","workspace");};
    req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
    req.onblocked=()=>reject(Error("Close other Firehose tabs and retry."));
  });
  const result=(db,store,mode,action)=>new Promise((resolve,reject)=>{
    const tx=db.transaction(store,mode);const request=action(tx.objectStore(store));let data;
    request.onsuccess=()=>{data=request.result;};
    tx.oncomplete=()=>resolve(data);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error||Error("Storage transaction aborted."));
  });
  let db,config,workspaceId,workspace=null,last=null,frame=null,token=null,timer=null,active=false;
  const state=root?q("[data-browser-status]"):null;
  const details=(record)=>{
    const r=record.report,s=r.split;const counts=r.counts;
    let text=counts.passed+" passed / "+Object.values(counts).reduce((a,b)=>a+b,0)+" local outcomes";
    if(s)text+="; "+(s.local_gate?"local gate passed":"local gate not passed")+
      (s.remaining?" · "+s.remaining+(s.local_gate?" awaiting a remote executor (not configured)":" remote tests blocked by local gate"):" · no remote checks needed");
    const d=el("details");d.append(el("summary",new Date(record.time).toLocaleString()+" · "+text));
    if(s)d.append(el("p","Local allocation: "+Math.round(s.ratio*100)+"% (selected "+s.selected+" of "+s.collected+"). This is self-reported local practice, not a server-verified grade."));
    if(r.tests?.length){
      let t=el("table"), tr=el("tr");for(const k of ["Test","Result","Time (ms; diagnostic)"])tr.append(el("th",k));t.append(tr);
      for(const x of r.tests){let row=el("tr");for(const c of [x.name,x.outcome,x.ms])row.append(el("td",String(c)));t.append(row);}d.append(t);
    }
    for(const x of r.efficiency||[]){
      d.append(el("h4","Efficiency: "+x.status),el("p",x.rule+" — "+x.message));
      d.append(el("p",(x.observations||[]).map(y=>y.pixels+" pixels: "+y.opcodes+" opcodes").join("; ")+(x.growth!==undefined?" (growth "+x.growth+"×; bound "+x.limit+"×)":"")));
    }
    if(r.profile?.length){d.append(el("h4","Function profiling (timings are diagnostic only)"));
      let t=el("table"),tr=el("tr");for(const k of ["Function","Calls","Self ms","Total ms"])tr.append(el("th",k));t.append(tr);
      for(const x of r.profile){let row=el("tr");for(const c of [x.name+" ("+x.file+":"+x.line+")",x.calls,x.self_ms,x.total_ms])row.append(el("td",String(c)));t.append(row);}d.append(t);}
    if(record.log){const log=el("details");log.append(el("summary","Pytest output"),el("pre",record.log));d.append(log);}
    return d;
  };
  function downloadReport(report){
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
    const a=el("a");a.href=url;a.download="firehose-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  async function render(){
    const target=root?q("[data-browser-results]"):history;if(!target||!db)return;
    let runs=await result(db,"runs","readonly",s=>s.index(root?"workspace":"owner").getAll(root?workspaceId:config.localStorageKey));
    runs.sort((a,b)=>b.time-a.time);target.replaceChildren();
    if(!runs.length)target.append(el("p","No browser test runs saved on this device."));
    for(const r of runs){
      let wrap=el("div");if(history){let a=el("a",r.lab);a.href="/fall26/labs/"+encodeURIComponent(r.lab);wrap.append(a);}
      wrap.append(details(r));const ex=el("button","Download report");ex.type="button";ex.onclick=()=>downloadReport(r.report);wrap.append(ex);const rm=el("button","Remove this local run");rm.type="button";
      rm.onclick=async()=>{if(confirm("Remove this report from this browser?")){await result(db,"runs","readwrite",s=>s.delete(r.id));await render();}};
      wrap.append(rm);target.append(wrap);
    }
  }
  function end(message){
    clearTimeout(timer);active=false;frame?.remove();frame=null;token=null;
    if(root){state.textContent=message;q("[data-run]").disabled=false;q("[data-cancel]").hidden=true;}
  }
  function filesText(){
    return workspace?.zip?"Saved ZIP: "+workspace.zipName+(workspace.code?"; saved code: "+workspace.codeName:"; using lab.py within ZIP"):"Choose your official lab ZIP first.";
  }
  async function persistWorkspace(){
    if(db){await result(db,"workspaces","readwrite",s=>s.put(workspace));}
    state.textContent=filesText()+(db?" · retained in this browser.":" · storage unavailable; not retained.");
  }
  async function saveLocal(report,log){
    last=report;const record={id:crypto.randomUUID(),workspace:workspaceId,owner:config.localStorageKey,lab:root.dataset.browserLab,time:Date.now(),report,log};
    if(!db){q("[data-browser-results]").replaceChildren(details(record));return false;}
    try{
      await result(db,"runs","readwrite",s=>s.put(record));
      const runs=await result(db,"runs","readonly",s=>s.index("workspace").getAll(workspaceId));
      runs.sort((a,b)=>b.time-a.time);
      for(const r of runs.slice(25))await result(db,"runs","readwrite",s=>s.delete(r.id));
      await render();return true;
    }catch(e){q("[data-browser-results]").replaceChildren(details(record));return false;}
  }
  function begin(){
    if(active||!config)return;
    if(!workspace?.zip){state.textContent="Choose your official lab ZIP first.";return;}
    active=true;last=null;token=crypto.randomUUID();q("[data-run]").disabled=true;
    q("[data-cancel]").hidden=false;q("[data-browser-export]").hidden=true;state.textContent="Starting private browser Python runtime…";
    frame=document.createElement("iframe");frame.hidden=true;frame.title="Isolated Python execution";
    frame.setAttribute("sandbox","allow-scripts");frame.src="/isolated-runner";root.append(frame);
    timer=setTimeout(()=>end("Safety timeout: stopped this browser run. This is not a grade. Retry or use your own Python installation."),180000);
  }
  addEventListener("message",async({source,data})=>{
    if(!active||source!==frame?.contentWindow||!data||data.channel!=="firehose-browser-v1")return;
    if(data.ready){
      try {
        const t=token;
        const read=path=>fetch(path).then(r=>{if(!r.ok)throw Error("Could not load runner");return r.text();});
        const [zip,code,runner,efficiency]=await Promise.all([workspace.zip.arrayBuffer(),workspace.code?.arrayBuffer(),read("/firehose-check.py"),read("/firehose-efficiency.py")]);
        if(!active||t!==token)return;
        frame.contentWindow.postMessage({channel:"firehose-browser-v1",kind:"run",token:t,zip,code,runner,efficiency,lab:root.dataset.browserLab,ratio:config.ratio},"*",[zip,...(code?[code]:[])]);
      }catch(e){end(e.message);}
      return;
    }
    if(data.token!==token)return;
    if(data.status){state.textContent=String(data.status).slice(0,200);return;}
    if(data.error){end(String(data.error).slice(0,500)+" Use local Python if your browser cannot run this lab.");return;}
    if(data.done){
      const r=data.done;
      if(r.lab!==root.dataset.browserLab||!r.split||r.split.ratio!==config.ratio||!r.counts||!Array.isArray(r.tests)||!Array.isArray(r.profile)){end("The local test result was malformed.");return;}
      if(JSON.stringify(r).length>110000){end("The local test report is too large.");return;}
      end("Local test run finished. Recording result…");
      const saved=await saveLocal(r,String(data.log||"").slice(0,10000));
      state.textContent=(r.split.local_gate?"Local gate passed.":"Local gate not passed.")+
        (r.split.remaining?(r.split.local_gate?" Remaining tests await remote configuration.":" Remote tests were not run."):" All selected tests were local.")+
        (saved?" Report saved on this device.":" Browser storage failed; download your report.");
      q("[data-browser-export]").hidden=false;
    }
  });
  async function init(){
    try{
      const res=await fetch("/api/local-config");
      if(!res.ok)throw Error("Enter the current invitation code to open your workspace.");
      config=await res.json();
      if(!config.localStorageKey||!Number.isFinite(config.ratio)||config.ratio<0||config.ratio>1)throw Error("Invalid local-testing configuration.");
      try{db=await getDB();}catch(_){}
      if(root) {
        workspaceId=config.localStorageKey+":"+root.dataset.browserLab;
        workspace=db?await result(db,"workspaces","readonly",s=>s.get(workspaceId)):null;
        workspace=workspace||{id:workspaceId,zip:null,code:null};
        q("[data-browser-config]").textContent="Local testing ratio: "+Math.round(config.ratio*100)+"%; remote execution not configured. Your ZIP and source remain on this device.";
        state.textContent=filesText()+(db?"":" Browser storage unavailable.");
        const zip=q("[data-zip]"), code=q("[data-code]");
        zip.onchange=async()=>{const file=zip.files[0];if(!file)return;if(file.size>8000000){state.textContent="ZIP too large. Use local Python.";return;}
          workspace.zip=file;workspace.zipName=file.name;try{await persistWorkspace();}catch(e){state.textContent="Storage error; current files available in this tab only.";}}
        code.onchange=async()=>{const file=code.files[0];if(!file)return;if(file.size>250000){state.textContent="Source file too large.";return;}
          workspace.code=file;workspace.codeName=file.name;try{await persistWorkspace();}catch(e){state.textContent="Storage error; current files available in this tab only.";}}
        q("[data-run]").onclick=begin;
        q("[data-cancel]").onclick=()=>end("Run stopped (no grade).");
        q("[data-reset]").onclick=async()=>{if(active)return;if(!confirm("Forget the saved ZIP and edited file for this lab? Saved reports will remain."))return;
          try{if(db)await result(db,"workspaces","readwrite",s=>s.delete(workspaceId));workspace={id:workspaceId,zip:null,code:null};zip.value="";code.value="";state.textContent=filesText();}
          catch(e){state.textContent="Could not remove saved files.";}}
        q("[data-browser-export]").onclick=()=>{if(last)downloadReport(last);};
      }
      if(db)await render();else if(history)history.replaceChildren(el("p","Browser storage unavailable."));
    }catch(e){if(state)state.textContent=e.message;else history.textContent=e.message;}
  }
  init();
})();
