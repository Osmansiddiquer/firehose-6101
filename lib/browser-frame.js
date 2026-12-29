
(() => {
  "use strict";
  const CDN="https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
  async function execute() {
    const cdn="https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
    let busy=false;
    self.onmessage=async e=>{
      if(busy)return;
      busy=true;
      const {zip,code,lab,runner,efficiency,ratio,scheme}=e.data;
      try{
        self.postMessage({status:"Loading Python 3.13 and test dependencies…"});
        importScripts(cdn+"pyodide.js");
        let log="";
        const append=t=>{if(log.length<10000)log+=String(t).slice(0,1000)+"\n";};
        const py=await loadPyodide({indexURL:cdn,stdout:append,stderr:append});
        await py.loadPackage(lab.startsWith("image_processing")?["pytest","pillow"]:["pytest"]);
        py.FS.writeFile("/official.zip",new Uint8Array(zip));
        if(code)py.FS.writeFile("/edited.py",new Uint8Array(code));
        if(typeof scheme==="string")py.FS.writeFile("/map_filter_reduce.scm",scheme);
        py.FS.writeFile("/runner.py",runner);
        py.FS.writeFile("/firehose_efficiency.py",efficiency);
        py.globals.set("firehose_lab",lab);
        py.globals.set("firehose_ratio",ratio);
        self.postMessage({status:"Running the official public tests…"});
        const report=await py.runPythonAsync(
          "import os, sys, tempfile, zipfile, runpy, shutil, pathlib\n"+
          "from pathlib import Path, PurePosixPath\n"+
          "work = Path('/firehose_work'); work.mkdir()\n"+
          "with zipfile.ZipFile('/official.zip') as z:\n"+
          "    entries=z.infolist()\n"+
          "    if len(entries)>1000 or sum(i.file_size for i in entries)>42000000:\n"+
          "        raise ValueError('This archive exceeds the browser runner limit. Use local Python instead.')\n"+
          "    for i in entries:\n"+
          "        path=PurePosixPath(i.filename)\n"+
          "        if path.is_absolute() or '..' in path.parts or '\\\\' in i.filename:\n"+
          "            raise ValueError('Unexpected path in archive.')\n"+
          "        dest=work.joinpath(*path.parts)\n"+
          "        if i.is_dir(): dest.mkdir(parents=True,exist_ok=True); continue\n"+
          "        dest.parent.mkdir(parents=True,exist_ok=True)\n"+
          "        with z.open(i) as a, dest.open('wb') as b: shutil.copyfileobj(a,b)\n"+
          "tests=[p for p in work.rglob('test.py') if p.with_name('lab.py').is_file() or Path('/edited.py').is_file()]\n"+
          "if len(tests)!=1: raise ValueError('Choose the original lab ZIP with one test.py and provide lab.py.')\n"+
          "os.chdir(tests[0].parent)\n"+
          "if Path('/edited.py').is_file(): shutil.copyfile('/edited.py','lab.py')\n"+
          "if firehose_lab=='lisp_2' and Path('/map_filter_reduce.scm').is_file():\n    Path('test_files').mkdir(exist_ok=True); shutil.copyfile('/map_filter_reduce.scm','test_files/map_filter_reduce.scm')\n"+
          "sys.path.insert(0, '/')\n"+
          "sys.argv=['/runner.py','--lab',firehose_lab,'--local-ratio',str(firehose_ratio),'--profile','--efficiency','--output','/firehose-report.json']\n"+
          "try:\n    runpy.run_path('/runner.py',run_name='__main__')\nexcept SystemExit:\n    pass\n"+
          "Path('/firehose-report.json').read_text(encoding='utf-8')"
        );
        self.postMessage({done:JSON.parse(report),log});
      }catch(err){
        self.postMessage({error:String(err?.message||err).split("\n").slice(-3).join(" ").slice(0,350)});
      }
    };
  }
  let worker=null,token=null;
  addEventListener("message",({source,data})=>{
    if(source!==parent || !data || data.channel!=="firehose-browser-v1")return;
    if(data.kind==="cancel"){worker?.terminate();worker=null;token=null;return;}
    if(data.kind!=="run"||worker||!data.zip||data.zip.byteLength>8000000||data.code?.byteLength>250000||
        (data.scheme!==null&&data.scheme!==undefined&&(typeof data.scheme!=="string"||new Blob([data.scheme]).size>250000))||typeof data.runner!=="string"||typeof data.efficiency!=="string"||!Number.isFinite(data.ratio)||data.ratio<0||data.ratio>1||!(/^[a-z0-9_]{2,40}$/).test(data.lab))return;
    token=data.token;
    const workerScript=new Blob(["("+execute.toString()+")()"],{type:"text/javascript"});
    const workerURL=URL.createObjectURL(workerScript);
    try {
      worker=new Worker(workerURL);
      const finish=(value)=>{parent.postMessage({channel:"firehose-browser-v1",token,...value},"*");worker?.terminate();worker=null;token=null;};
      worker.onmessage=({data: d})=>{
        if(d.done||d.error)finish(d);
        else if(d.status)parent.postMessage({channel:"firehose-browser-v1",token,status:d.status},"*");
      };
      worker.onerror=()=>finish({error:"The browser runtime could not start. Use the local runner below."});
      worker.postMessage({zip:data.zip,code:data.code,lab:data.lab,runner:data.runner,efficiency:data.efficiency,ratio:data.ratio,scheme:data.scheme},[data.zip,...(data.code?[data.code]:[])]);
    }catch{
      parent.postMessage({channel:"firehose-browser-v1",token,error:"This browser does not support the isolated Python worker."},"*");
    }finally{URL.revokeObjectURL(workerURL);}
  });
  parent.postMessage({channel:"firehose-browser-v1",ready:true},"*");
})();
