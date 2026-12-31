/* Lossless GTDR v2. Decode one band at a time to limit peak memory.
   tools/water_native.py verifies the original GeoTIFF and every row. */
async function loadNativeWater(progress) {
  "use strict";
  const root="media/gtdr-v2/", width=8192, rows=512;
  const response=await fetch(root+"manifest.json");
  if(!response.ok)throw Error("GTDR index");
  const info=await response.json();
  if(info.source!=="92dd2c8850b128f9dcceb400f1367e3df96229f5309840fee4275b74f192ea11"||
     info.blocks.length!==8||info.cells!==30773408)throw Error("GTDR source");
  const z=new Int16Array(width*4096);
  for(const [index,block] of info.blocks.entries()){
    const res=await fetch(root+index+".bin");
    if(!res.ok)throw Error("GTDR band "+index);
    const packed=await res.arrayBuffer();
    if(packed.byteLength!==block.bytes)throw Error("GTDR length");
    const hash=new Uint8Array(await crypto.subtle.digest("SHA-256",packed));
    if(Array.from(hash,b=>b.toString(16).padStart(2,"0")).join("")!==block.sha256)
      throw Error("GTDR checksum");
    const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream("deflate"));
    const raw=await new Response(stream).arrayBuffer();
    if(raw.byteLength!==width*rows*2)throw Error("GTDR shape");
    const deltas=new DataView(raw);
    let offset=index*width*rows;
    for(let j=0;j<rows;j++){
      let height=0;
      for(let x=0;x<width;x++){
        height+=deltas.getInt16(2*(j*width+x),true);
        z[offset++]=height; // Signed 16-bit wrap also restores the -32768 missing code.
      }
    }
    progress(index+1);
  }
  const model=buildWaterModel(z,width);
  if(model.cells!==info.cells||model.min!==-2951||model.max!==11687)throw Error("GTDR range");
  return {z,model,render:waterView(z,width),width};
}
