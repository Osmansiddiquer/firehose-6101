/* On-demand transfer of the student-selected public official starter archive.
 * No upstream credentials, redirects, arbitrary URLs, permanent cache, or code upload. */
const MAX=8_000_000;
const recently=new Map();
export async function publicStarter(req,url,learner,allowlist,env,response,json){
  if(req.method!=="GET")return json({error:"Method not allowed."},405);
  if(req.headers.get("x-firehose-download")!=="1"||!["same-origin",null].includes(req.headers.get("sec-fetch-site")))return json({error:"Open the lab page first."},403);
  const lab=url.searchParams.get("lab");
  if(url.searchParams.getAll("lab").length!==1||!Object.hasOwn(allowlist,lab))return json({error:"Unknown lab."},404);
  const target=new URL(allowlist[lab]);
  if(target.protocol!=="https:"||target.hostname!=="py.mit.edu"||target.port||target.username||target.password||target.pathname!=="/fall26/lab_distribution.zip"||target.searchParams.size!==1||
     JSON.stringify(JSON.parse(target.searchParams.get("path")))!==JSON.stringify(["fall26","labs",lab]))return json({error:"Invalid archive source."},503);
  const now=Date.now();for(const [k,t] of recently)if(now-t>15_000)recently.delete(k);
  const key=learner+":"+lab;if(recently.has(key)||recently.size>1000)return json({error:"Retry the download in a few seconds, or use the official link."},429);
  recently.set(key,now);
  let upstream;
  try{upstream=await (env.fetchStarter||fetch)(target,{redirect:"error",cache:"no-store",headers:{accept:"application/zip"},signal:AbortSignal.timeout(45_000)});}
  catch{return json({error:"The original archive could not be reached. Use the official download link or retry."},502);}
  const length=Number(upstream.headers.get("content-length"));
  if(upstream.status!==200||!upstream.body||!/^application\/(?:zip|x-zip-compressed)(?:;|$)/i.test(upstream.headers.get("content-type")||"")||!Number.isSafeInteger(length)||length<4||length>MAX){
    await upstream.body?.cancel().catch(()=>{});return json({error:"The official archive was unavailable or exceeded the browser limit. Use the original download link."},502);
  }
  let count=0;
  const body=upstream.body.pipeThrough(new TransformStream({
    transform(chunk,controller){count+=chunk.byteLength;if(count>length||count>MAX)throw Error("Archive exceeds limit");controller.enqueue(chunk);},
    flush(){if(count!==length)throw Error("Incomplete archive");}
  }));
  // Omit Content-Length intentionally: the Vercel handler streams instead of buffering.
  return response(body,"application/zip",200,{"content-disposition":'attachment; filename="'+lab+'.zip"',"x-firehose-starter-stream":"1"});
}
