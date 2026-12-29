/* Read one public starter file from the student's local ZIP. No extraction to disk. */
export async function extractStarter(blob) {
  if(!blob||blob.size>8_000_000)throw Error("ZIP exceeds the browser limit.");
  const bytes=new Uint8Array(await blob.arrayBuffer()), view=new DataView(bytes.buffer);
  const u16=p=>view.getUint16(p,true),u32=p=>view.getUint32(p,true);
  let end=-1;
  for(let p=bytes.length-22;p>=Math.max(0,bytes.length-65557);p--){
    if(u32(p)===0x06054b50&&p+22+u16(p+20)===bytes.length){end=p;break;}
  }
  if(end<0||u16(end+4)||u16(end+6))throw Error("Invalid or unsupported ZIP.");
  const entries=u16(end+10),start=u32(end+16),size=u32(end+12);
  if(entries>1000||start+size>end)throw Error("ZIP directory exceeds the browser limit.");
  let matches=[];
  for(let p=start,i=0;i<entries;i++){
    if(p+46>end||u32(p)!==0x02014b50)throw Error("Invalid ZIP directory.");
    const n=u16(p+28),x=u16(p+30),c=u16(p+32),next=p+46+n+x+c;
    if(next>end)throw Error("Invalid ZIP directory.");
    const path=new TextDecoder().decode(bytes.subarray(p+46,p+46+n));
    if(path.startsWith("/")||path.includes("\\")||path.split("/").includes(".."))throw Error("Unexpected archive path.");
    if(path.split("/").pop()==="lab.py")matches.push({offset:u32(p+42),method:u16(p+10),flags:u16(p+8),compressed:u32(p+20),length:u32(p+24)});
    p=next;
  }
  if(matches.length===0)return null;
  if(matches.length!==1)throw Error("Expected one lab.py in the ZIP.");
  const e=matches[0],p=e.offset;
  if(e.length>250000||e.flags&1||p+30>start||u32(p)!==0x04034b50)throw Error("Unsupported starter file.");
  const data=p+30+u16(p+26)+u16(p+28);
  if(data+e.compressed>start)throw Error("Invalid ZIP file data.");
  const raw=bytes.subarray(data,data+e.compressed);
  let out;
  if(e.method===0)out=raw;
  else if(e.method===8){
    const reader=new Blob([raw]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();
    const parts=[];let total=0;
    try{while(true){const {value,done}=await reader.read();if(done)break;total+=value.byteLength;if(total>250000||total>e.length)throw Error("Starter file exceeded its size.");parts.push(value);}}
    finally{await reader.cancel().catch(()=>{});}
    out=new Uint8Array(total);let at=0;for(const part of parts){out.set(part,at);at+=part.byteLength;}
  }else throw Error("Unsupported ZIP compression.");
  if(out.byteLength!==e.length)throw Error("Invalid starter file length.");
  return new TextDecoder("utf-8",{fatal:true}).decode(out);
}
