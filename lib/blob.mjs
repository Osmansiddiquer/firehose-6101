import {put,get,list,del} from "@vercel/blob";
// Token/OIDC credentials resolve on the server via the Vercel SDK.
const config = env => env.BLOB_READ_WRITE_TOKEN ? {token:env.BLOB_READ_WRITE_TOKEN} : {};
const valid = p=>typeof p==="string"&&/^firehose\/v1\/[0-9a-f]{32}\/\d{14}_[0-9a-f-]{36}_[a-z0-9_]+_[0-9-]+_[0-9-]+\.json$/.test(p);
// Small files with one per student: what is done, and the name they gave.
const progress = p=>typeof p==="string"&&/^firehose\/(?:progress|names)\/[0-9a-f]{32}\.json$/.test(p);
function ensure(path){if(!valid(path)&&!progress(path))throw Error("Invalid report object.");}
export function makeBlobStore(env=process.env, sdk={put,get,list,del}){
 const auth=config(env);
 return {
 async list(prefix){
  if(prefix==="firehose/progress/"||prefix==="firehose/names/"){ // For the instructor page: everybody.
   const blobs=[];let cursor;
   do{const part=await sdk.list({prefix,limit:1000,cursor,...auth});blobs.push(...part.blobs);cursor=part.hasMore?part.cursor:undefined;}while(cursor&&blobs.length<5000);
   return {blobs,hasMore:!!cursor};
  }
  if(!/^firehose\/v1\/[0-9a-f]{32}\/$/.test(prefix))throw Error("Invalid storage prefix.");
  // List metadata only; cap the number of objects processed.
  return sdk.list({prefix,limit:101,...auth});
 },
 async put(path,report){
  ensure(path);
  const text=JSON.stringify(report);if(Buffer.byteLength(text)>110000)throw Error("Report too large.");
  await sdk.put(path,text,{access:"private",contentType:"application/json",addRandomSuffix:false,allowOverwrite:progress(path),cacheControlMaxAge:60,...auth});
 },
 async get(path){
  ensure(path);
  const r=await sdk.get(path,{access:"private",useCache:false,...auth});
  if(!r||r.statusCode!==200||!r.stream)return null;
  if(r.blob?.size>110000){await r.stream.cancel();return null;}
  const reader=r.stream.getReader();const chunks=[];let size=0;
  try{while(true){const {done,value}=await reader.read();if(done)break;if((size+=value.byteLength)>110000){await reader.cancel();return null;}chunks.push(Buffer.from(value));}
   return JSON.parse(Buffer.concat(chunks,size).toString("utf8"));
  }catch(e){if(progress(path))throw e;return null;} // An unreadable progress file must not be replaced.
 },
 async del(path){ensure(path);await sdk.del(path,auth);}
 };
}
