/* Local-only reading practice. Never execute answers or send them to a server. */
(() => {
  "use strict";
  const boxes = Array.from(document.querySelectorAll("[data-fh-practice]"));
  if (!boxes.length) return;
  const slug=location.pathname.replace(/\/+$/,"").split("/").pop();
  const openDb=()=>new Promise((resolve,reject)=>{
    const r=indexedDB.open("firehose-reading-practice-v1",1);
    r.onupgradeneeded=()=>{if(!r.result.objectStoreNames.contains("answers"))r.result.createObjectStore("answers");};
    r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error("Storage blocked"));
  });
  const transaction=(db,mode,key,value)=>new Promise((resolve,reject)=>{
    const tx=db.transaction("answers",mode),store=tx.objectStore("answers");
    const r=mode==="readwrite"?store.put(value,key):store.get(key);
    let result;
    r.onsuccess=()=>{result=r.result};tx.oncomplete=()=>resolve(result);
    tx.onabort=tx.onerror=()=>reject(tx.error||r.error);
  });
  const storagePromise=Promise.all([
    fetch("/api/local-config",{credentials:"same-origin",cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Session");return r.json()}),
    openDb()
  ]).then(([config,db])=>{
    if(typeof config.localStorageKey!=="string"||config.localStorageKey.length<12)throw Error("Session");
    return {prefix:config.localStorageKey+"/"+slug+"/",db};
  });
  const keysPromise=fetch("/assets/practice-keys.json",{credentials:"same-origin",cache:"no-store"}).then(r=>r.ok?r.json():{}).catch(()=>({}));
  const normalized=s=>String(s).replace(/\r\n?/g,"\n").split("\n").map(line=>line.trim()).join("\n").trim();
  function value(fields,kind){
    if(kind==="radio")return fields.find(x=>x.checked)?.value??"";
    if(kind==="checkbox")return fields.filter(x=>x.checked).map(x=>x.value);
    return fields[0].value;
  }
  function apply(fields,kind,v){
    if(kind==="radio")fields.forEach(x=>{x.checked=x.value===v});
    else if(kind==="checkbox"&&Array.isArray(v))fields.forEach(x=>{x.checked=v.includes(x.value)});
    else if(typeof v==="string")fields[0].value=v;
  }
  function displayCheck(box,key,v){
    const feedback=box.querySelector("[data-fh-feedback]");
    if(!feedback)return;
    if(!key){feedback.textContent="Independent feedback is unavailable for this question.";return;}
    if(typeof v!=="string"||!v.trim()){feedback.textContent="Enter an answer first.";return;}
    // Whitespace inside quoted strings remains significant. No eval or student code execution.
    const candidate=normalized(v);
    const ok=key.answers.some(answer=>normalized(answer)===candidate);
    feedback.textContent=ok?"Matches the independent practice answer.":"Does not match the independent practice answer. Equivalent representations may not be recognized.";
    feedback.classList.toggle("fh-correct",ok);
  }
  boxes.forEach(box=>{
    const qid=box.dataset.fhPractice,kind=box.dataset.fhKind,fields=Array.from(box.querySelectorAll("[data-fh-answer]"));
    const status=box.querySelector("[data-fh-status]");
    let dirty=false, serial=Promise.resolve(),revision=0,storedCheck=false;
    const write=(explicit=false,check=false)=>{
      const seq=++revision,v=value(fields,kind);
      if(check)storedCheck=true;
      status.textContent="Saving locally…";
      serial=serial.catch(()=>{}).then(()=>storagePromise).then(({prefix,db})=>
        transaction(db,"readwrite",prefix+qid,{value:v,checked:storedCheck}))
        .then(()=>{if(seq===revision)status.textContent="Saved on this browser."})
        .catch(()=>{if(seq===revision)status.textContent="Not saved: local browser storage is unavailable."});
    };
    storagePromise.then(async({prefix,db})=>{
      const record=await transaction(db,"readonly",prefix+qid);
      if(record&&!dirty){apply(fields,kind,record.value);storedCheck=record.checked===true;
        status.textContent="Saved on this browser.";
        if(storedCheck)displayCheck(box,(await keysPromise)[slug+"/"+qid],record.value);
      }
    }).catch(()=>{status.textContent="Local browser storage is unavailable.";});
    fields.forEach(field=>field.addEventListener("input",()=>{
      dirty=true;storedCheck=false;const feedback=box.querySelector("[data-fh-feedback]");
      if(feedback)feedback.textContent="";write();
    }));
    box.querySelector("[data-fh-save]").addEventListener("click",()=>{dirty=true;write(true)});
    const check=box.querySelector("[data-fh-check]");
    if(check)check.addEventListener("click",async()=>{
      dirty=true;displayCheck(box,(await keysPromise)[slug+"/"+qid],value(fields,kind));write(true,true);
    });
  });
})();
