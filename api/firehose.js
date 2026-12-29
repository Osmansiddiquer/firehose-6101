import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
import app from "../lib/app.mjs";
import {makeBlobStore} from "../lib/blob.mjs";
function originFor(req,env){
 const host=req.headers.host;
 if(typeof host!=="string"||!/^(?:[a-z0-9-]+\.)*[a-z0-9-]+(?::\d{1,5})?$/i.test(host))throw Error("Invalid host");
 const local=/^(localhost|127\.0\.0\.1)(:\d+)?$/i.test(host);
 // Vercel terminates TLS. Never use a client-supplied forwarded host/protocol.
 return (local&&!env.VERCEL?"http":"https")+"://"+host;
}
function requestPath(req,origin){
 const u=new URL(req.url||"/",origin);
 if(u.origin!==origin)throw Error("Invalid URL");
 // Vercel rewrite may pass a rewritten request URL or the original URL.
 // In a rewritten request, explicit captured route preserves nested paths.
 if(u.pathname==="/api/firehose"||u.pathname==="/api/firehose.mjs"){
  const paths=u.searchParams.getAll("__fh_path");
  if(paths.length!==1)throw Error("Invalid route capture");
  const p=paths[0];
  if(p.length>500||/[\x00-\x20\x7f?#\\]/.test(p)||p.startsWith("//")||p.split("/").includes(".."))throw Error("Invalid route");
  u.pathname="/"+p.replace(/^\/+/,"");
 }
 u.searchParams.delete("__fh_path");
 return u;
}
export async function adapt(req,env=process.env,storage=makeBlobStore(env)){
 let origin,url;
 try{origin=originFor(req,env);url=requestPath(req,origin);}catch{return new Response("Bad request",{status:400});}
 const headers=new Headers();
 for(const [k,v] of Object.entries(req.headers)){if(typeof v==="string")headers.set(k,v);else if(Array.isArray(v))headers.set(k,v.join(", "));}
 const method=(req.method||"GET").toUpperCase(), init={method,headers};
 if(!["GET","HEAD","DELETE"].includes(method)){
  const limit=url.pathname==="/enter"?1500:110000;
  if(Number(headers.get("content-length")||0)>limit)return new Response("Request too large",{status:413});
  let data;
  try{
   const value=req.body;
   if(Buffer.isBuffer(value)||typeof value==="string")data=Buffer.from(value);
   else if(value!==null&&value!==undefined){
    const mime=(headers.get("content-type")||"").split(";")[0].toLowerCase();
    if(mime==="application/x-www-form-urlencoded"){
     const form=new URLSearchParams();
     for(const [key,v] of Object.entries(value))for(const entry of Array.isArray(v)?v:[v])form.append(key,String(entry));
     data=Buffer.from(form.toString());
    }else data=Buffer.from(JSON.stringify(value));
   }else{
    const chunks=[];let size=0;for await(const c of req){const b=Buffer.from(c);size+=b.length;if(size>limit)return new Response("Request too large",{status:413});chunks.push(b);}data=Buffer.concat(chunks,size);
   }
  }catch{return new Response("Bad request",{status:400});}
  if(data.length>limit)return new Response("Request too large",{status:413});
  headers.set("content-length",String(data.length));init.body=data;
 }
 try{return await app.fetch(new Request(url,init),{...env,storage});}
 catch{return new Response("Request could not complete",{status:500,headers:{"cache-control":"no-store"}});}
}
export default async function handler(req,res){
 const r=await adapt(req);
 res.statusCode=r.status;
 for(const [k,v] of r.headers)if(k!=="set-cookie")res.setHeader(k,v);
 const cookies=r.headers.getSetCookie();if(cookies.length)res.setHeader("set-cookie",cookies);
 if(r.headers.get("x-firehose-starter-stream")==="1"&&r.body){
   // Keep archive transfer streaming to avoid Vercel's buffered-response cap.
   res.flushHeaders?.();
   try{await pipeline(Readable.fromWeb(r.body),res);}catch{res.destroy();}
   return;
 }
 res.end(Buffer.from(await r.arrayBuffer()));
}
