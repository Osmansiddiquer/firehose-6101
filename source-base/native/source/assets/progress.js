(() => {
  "use strict";
  const q=(selector,parent=document)=>parent.querySelector(selector);
  function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;}
  function nativeTable(head, rows){
    const table=el("table");
    const th=el("thead");const hr=el("tr");
    for(const text of head)hr.append(el("th",text));th.append(hr);table.append(th);
    const tb=el("tbody");
    for(const row of rows){const tr=el("tr");for(const value of row){let td=el("td");if(value instanceof Node)td.append(value);else td.textContent=value;tr.append(td);}tb.append(tr);}
    table.append(tb);return table;
  }
  async function api(path,opts){
    const r=await fetch(path, opts);const d=await r.json();
    if(!r.ok)throw Error(d.error||"Request failed");
    return d;
  }
  const reportView=q("[data-firehose-lab]");
  const progress=q("[data-firehose-progress]");
  function summary(r) {
    const c=r.counts;const total=Object.values(c).reduce((a,b)=>a+b,0);
    return total ? c.passed+" of "+total+" passed; "+c.failed+" failed"
      +(c.error?", "+c.error+" errors":"")+(c.skipped+c.xfailed?", "+(c.skipped+c.xfailed)+" skipped / xfailed":"")
      : r.collection_errors ? "Tests could not be collected" : "No test outcomes";
  }
  function date(ms){return new Date(ms).toLocaleString();}
  function labLink(run){const a=el("a",run.title);a.href="/fall26/labs/"+encodeURIComponent(run.lab);return a;}
  function testRun(run){
    const d=run.report;const det=el("details");det.append(el("summary",date(run.time)+" · "+summary(d)));
    det.append(el("p","Python "+d.python+" · "+Math.round(d.duration_ms)+" ms · suite "+d.suite_sha256.slice(0,12)));
    if(d.deselected||d.collection_errors)det.append(el("p",d.deselected+" deselected; "+d.collection_errors+" collection errors."));
    if(d.tests.length)det.append(nativeTable(["Test","Result","Time (ms)"],d.tests.map(t=>[t.name,t.outcome,t.ms])));
    if(d.profile.length){det.append(el("h3","Function Profiling"));det.append(nativeTable(["Function","Calls","Self (ms)","Total (ms)"],d.profile.map(t=>[t.name+" ("+t.file+":"+t.line+")",t.calls,t.self_ms,t.total_ms])));}
    return det;
  }
  async function refreshLab(){
    const out=q("[data-runs]",reportView);
    try{
      const {runs}=await api("/api/runs?lab="+encodeURIComponent(reportView.dataset.firehoseLab));
      out.replaceChildren(el("h3","Recent Test Runs"));
      if(!runs.length)out.append(el("p","No reports saved for this lab."));
      for(const r of runs)out.append(testRun(r));
    }catch(e){out.replaceChildren(el("p",e.message));}
  }
  if(reportView){
    const save=q("[data-save]",reportView), input=q("[data-report-file]",reportView), status=q("[data-status]",reportView);
    save.addEventListener("click",async()=>{
      const f=input.files[0];
      if(!f||f.size>110000){status.textContent="Select a Firehose report JSON file smaller than 110 KB.";return;}
      save.disabled=true;
      try{
        const report=JSON.parse(await f.text());
        if(report.lab!==reportView.dataset.firehoseLab)throw Error("This report is for a different lab.");
        await api("/api/runs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(report)});
        status.textContent="Report saved: "+summary(report)+".";
        input.value="";await refreshLab();
      }catch(e){status.textContent=e.message;}
      finally{save.disabled=false;}
    });
    refreshLab();
  }
  async function refreshProgress(){
    try{
      const {runs}=await api("/api/runs");
      if(!runs.length){progress.replaceChildren(el("p","No test reports saved yet."));return;}
      progress.replaceChildren(nativeTable(["Lab","Last recorded","Result",""],runs.map(r=>{
        const button=el("button","Remove");button.type="button";
        button.addEventListener("click",async()=>{
          if(!window.confirm("Remove this saved test report?"))return;
          button.disabled=true;
          try{await api("/api/runs?id="+encodeURIComponent(r.id),{method:"DELETE"});await refreshProgress();}
          catch(e){button.disabled=false;button.textContent="Try again";const status=el("p",e.message);status.setAttribute("role","status");progress.prepend(status);}
        });
        return [labLink(r),date(r.time),summary(r.report),button];
      })));
    }catch(e){progress.replaceChildren(el("p",e.message));}
  }
  if(progress){
    const btn=q("[data-recovery]");const val=q("[data-recovery-value]");
    btn.addEventListener("click",async()=>{
      if(val.textContent){val.textContent="";btn.textContent="Show my recovery key";return;}
      try{val.textContent=(await api("/api/recovery")).key;btn.textContent="Hide recovery key";}
      catch(e){val.textContent=e.message;}
    });
    refreshProgress();
  }
})();
