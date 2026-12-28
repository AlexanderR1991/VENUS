// Arecibo 2015, PDS4. Read only the TIFF index and the strips we need.
import {execFileSync} from "node:child_process";
import {writeFileSync} from "node:fs";
import {crc32,deflateSync} from "node:zlib";
import assert from "node:assert/strict";
const url="https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2015_north_ocp_tiff.tif";
const read=(a,b)=>{
 const data=execFileSync("curl",["-fsSL","--max-time","75","--retry","2","--max-filesize","14000000","-r",a+"-"+b,url],{maxBuffer:14000000});
 assert.equal(data.length,b-a+1);
 return data;
};
const header=read(0,7);
assert.equal(header.readUInt32LE(0),0x002a4949);
const offset=header.readUInt32LE(4);
console.log("INDEX",offset);
const table=read(offset,Math.min(offset+1023,240096357));
const tags={};
for(let i=0;i<table.readUInt16LE(0);i++){
 const o=2+12*i,tag=table.readUInt16LE(o),type=table.readUInt16LE(o+2),n=table.readUInt32LE(o+4),addr=table.readUInt32LE(o+8);
 console.log("TAG",tag,type,n,addr);
 if(![256,257,258,259,262,273,274,277,278,279].includes(tag)) continue;
 assert.ok([3,4].includes(type));
 const s=type===3?2:4;
 const v=n*s<=4?table.subarray(o+8,o+12):read(addr,addr+n*s-1);
 tags[tag]=Array.from({length:n},(_,k)=>v.readUIntLE(k*s,s));
}
const [w]=tags[256], [h]=tags[257], [rps]=tags[278], strips=tags[273];
assert.deepEqual([w,h,tags[258][0],tags[259][0],tags[262][0],tags[274]?.[0]??1,tags[277]?.[0]??1],[20000,12000,8,1,1,1,1]);
const lat=65.13706,lon=6.32226,deg=Math.PI/180;
function proj(phi,lambda){
 return [10000+(lambda+25)*105.609873*Math.cos(phi*deg)-.5,9359.753174046-phi*105.609873-.5];
}
const [xc,yc]=proj(lat,lon);
console.log('POSITION',xc,yc, "strips",rps,strips.length);
const R=212;
const y0=Math.floor(yc)-R;
const first=Math.floor(y0/rps), last=Math.floor((y0+2*R+1)/rps);
for(let s=first;s<=last;s++){
 assert.equal(strips[s]-strips[first],(s-first)*w*rps);
 assert.equal(tags[279][s],w*rps);
}
const rows=read(strips[first],strips[last]+w*rps-1);
function point(east,north){
 const latitude=lat+north/105.609873;
 const longitude=lon+east/(105.609873*Math.cos(latitude*deg));
 const [x,y]=proj(latitude,longitude);
 return rows[(Math.round(y)-first*rps)*w+Math.round(x)];
}
function grid(width,height){
 const pixels=Buffer.alloc(width*height);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++)pixels[y*width+x]=point(x-(width-1)/2,(height-1)/2-y);
 const counts=Array(256).fill(0);
 for(const p of pixels)counts[p]++;
 const sorted=Uint8Array.from(pixels).sort();
 console.log("MAP",width,height,"zero",counts[0],"saturated",counts[255],"distribution",[0,.01,.05,.5,.95,.99,1].map(q=>sorted[Math.floor((sorted.length-1)*q)]).join(","));
 return pixels;
}
// One display pixel block represents one sample. Apply the same linear ramp to both maps.
function save(file,w,h,zoom){
 const pix=grid(w,h);
 const u32=n=>{const b=Buffer.alloc(4);b.writeUInt32BE(n);return b};
 const chunk=(tag,data)=>{
  const body=Buffer.concat([Buffer.from(tag),data]);
  return Buffer.concat([u32(data.length),body,u32(crc32(body))]);
 };
 const bytes=Buffer.alloc((w*zoom+1)*h*zoom);
 for(let y=0;y<h*zoom;y++)for(let x=0;x<w*zoom;x++){
   const k=Math.floor(y/zoom)*w+Math.floor(x/zoom);
   bytes[y*(w*zoom+1)+x+1]=Math.min(255,Math.max(0,Math.round((pix[k]-115)*255/132)));
 }
 const header=Buffer.concat([u32(w*zoom),u32(h*zoom),Buffer.from([8,0,0,0,0])]);
 writeFileSync(file,Buffer.concat([Buffer.from("89504e470d0a1a0a","hex"),
    chunk("IHDR",header),chunk("IDAT",deflateSync(bytes,{level:0})),chunk("IEND",Buffer.alloc(0))]));
}
save('maxwell.png',241,161,3);
save('a3.png',29,29,10);
