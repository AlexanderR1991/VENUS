// Register the exact FMAP window bounds with GTDR pixel centres.
const W = 8192, H = 4096, ROWS = 512;
const bands = new Map();
const directory = 'media/gtdr-v2/';
const source = '92dd2c8850b128f9dcceb400f1367e3df96229f5309840fee4275b74f192ea11';
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export async function fetchOK(url) {
  const r = await fetch(url);
  if (!r.ok) throw Error(url);
  return r;
}

async function unpack(index, block) {
  const data = await (await fetchOK(directory + index + '.bin')).arrayBuffer();
  const sha = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
  if (data.byteLength !== block.bytes ||
      Array.from(sha, v => v.toString(16).padStart(2, '0')).join('') !== block.sha256) throw Error('GTDR checksum');
  const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate'));
  const d = new DataView(await new Response(stream).arrayBuffer());
  if (d.byteLength !== W * ROWS * 2) throw Error('GTDR dimensions');
  const z = new Int16Array(W * ROWS);
  for (let i=0; i<z.length; i++) z[i]=(i%W ? z[i-1] : 0) + d.getInt16(2*i,true);
  return z;
}

export function extent(b) {
  const x = (b.west + 180) * W / 360 - .5;
  const y = (90 - b.north) * H / 180 - .5;
  const dx = ((b.east-b.west+360)%360)*W/360, dy = (b.north-b.south)*H/180;
  if (!(dx>0 && dx<400 && dy>0 && dy<100 && y>=0 && y+dy<H-1)) throw Error('GTDR footprint');
  return {x, y, dx, dy};
}

export async function topography(b) {
  const {y,dy} = extent(b);
  const info = await (await fetchOK(directory+'manifest.json')).json();
  if (info.source!==source || info.blocks.length!==8) throw Error('GTDR source');
  const loaded = new Map();
  for(let i=Math.floor(y/ROWS);i<=Math.floor(Math.ceil(y+dy)/ROWS);i++){
    if (!bands.has(i)) {
      if (bands.size>=3) bands.delete(bands.keys().next().value);
      bands.set(i,unpack(i,info.blocks[i]).catch(e=>{bands.delete(i);throw e;}));
    }
    loaded.set(i,await bands.get(i));
  }
  return terrain(b, (x,y) => loaded.get(Math.floor(y/ROWS))[(y%ROWS)*W+x]);
}

export function terrain(b, sample) {
  const {x,y,dx,dy}=extent(b);
  function at(i,j) {
    const value=sample((i%W+W)%W,j);
    return value===-32768 ? NaN : value;
  }
  let min=Infinity, max=-Infinity, n=0, total=0;
  for(let j=Math.ceil(y);j<y+dy;j++) for(let i=Math.ceil(x);i<x+dx;i++) {
    const z=at(i,j);
    total++;
    if(Number.isFinite(z)){min=Math.min(z,min);max=Math.max(z,max);n++;}
  }
  // Reject missing contributors. Never turn a gap into a valley.
  function height(u,v){
    const a=x+dx*u, c=y+dy*v, i=Math.floor(a), j=Math.floor(c);
    const mix=(l,r,t)=>t===0 ? l : l+(r-l)*t;
    return mix(mix(at(i,j),at(i+1,j),a-i),mix(at(i,j+1),at(i+1,j+1),a-i),c-j);
  }
  return {min,max,n,total,height,width:b.width*.075,depth:b.height*.075,
          stepX:4.641*Math.cos((b.north+b.south)*Math.PI/360)};
}

export async function radar(row) {
  const svg=await (await fetchOK(row.image)).text();
  if (!svg.includes('data-source-sha256="'+row.id)) throw Error('FMAP identity');
  const layers=Array.from(svg.matchAll(/href="(data:image\/(?:jpeg|png);base64,[A-Za-z0-9+/=]+)"/g),m=>m[1]);
  if(![1,2].includes(layers.length)) throw Error('FMAP layers');
  const [img,mask]=await Promise.all(layers.map(async url=>{
    const i=new Image(); i.src=url; await i.decode(); return i;
  }));
  const c=document.createElement('canvas'), w=c.width=img.width, h=c.height=img.height;
  const ctx=c.getContext('2d',{willReadFrequently:true});
  ctx.drawImage(img,0,0);
  const data=ctx.getImageData(0,0,w,h).data;
  if(mask){
    ctx.clearRect(0,0,w,h);
    ctx.drawImage(mask,0,0);
    const gaps=ctx.getImageData(0,0,w,h).data;
    // The mask PNG is transparent over valid cells and opaque black over gaps.
    for(let i=3;i<data.length;i+=4) if (gaps[i]) data[i]=0;
  }
  return {data,w,h};
}
