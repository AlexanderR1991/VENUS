import assert from "node:assert/strict";
import {network} from "../site/radar-network.mjs";

function sample(kind, angle=0, size=128, invert=false) {
  const a=new Float32Array(size*size), c=Math.cos(angle), s=Math.sin(angle);
  let seed=9421;
  for(let i=0;i<a.length;i++){
    const u=(i%size+.5)*128/size-64,v=(Math.floor(i/size)+.5)*128/size-64;
    const x=u*c+v*s,y=v*c-u*s;
    const upright=Math.abs(y)<26 && [-34,-8,34].some(p=>Math.abs(x-p)<1.9);
    const across=Math.abs(x)<36 && Math.abs(Math.abs(y)-24)<1.9;
    const line=kind==="blocks" ? upright||across :
      kind==="stripes" ? upright :
      kind==="broken" ? upright || (across && Math.abs(x-12)>8) :
      kind==="cross" ? Math.min(Math.abs(x),Math.abs(y))<1.9 :
      kind==="bend" ? Math.abs(y-16*Math.sin(x/22))<1.9 :
      kind==="fork" ? (y>0?Math.abs(x)<1.9:Math.abs(Math.abs(x)+y*.8)<2.1) :
      kind==="ring" ? Math.abs(Math.hypot(x,y)-28)<1.9 : false;
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    a[i]=kind==="noise" ? 128+((seed>>>24)-128)*.46 : 110+(line?(invert?-80:80):0);
  }
  return a;
}

function down(a, size) {
  const scale=Math.sqrt(a.length)/size;
  const b=new Float32Array(size*size);
  for (let i=0;i<a.length;i++) {
    const x=i%(scale*size), y=Math.floor(i/(scale*size));
    b[Math.floor(y/scale)*size+Math.floor(x/scale)]+=a[i]/(scale*scale);
  }
  return b;
}
const angles=[0,.19,.41,.62,.84,1.07,1.24,1.46];
function trials() {
  const originals=angles.map(theta=>sample("blocks",theta,384));
  for (const size of [128,96,64,48,32,24]) {
    const found=originals.map(a=>network(down(a,size),size,size).bright);
    const pairs=found.filter(g=>g.pairs===1).length;
    const complete=found.filter(g=>g.pairs===1 && g.nodes.length===2 && g.cells.length===2).length;
    console.log("GRID",size,pairs,complete);
    if (size===128) assert.equal(complete,angles.length);
    if (size===24) assert.equal(complete,0);
  }
}
trials();
for (const angle of [0,.31,.89]) {
  for (const invert of [true,false]) {
    const detect=kind=>network(sample(kind,angle,128,invert),128,128)[invert?"dark":"bright"];
    const blocks=detect("blocks");
    assert.equal(blocks.nodes.length,2);
    assert.equal(blocks.pairs,1);
    assert.equal(detect("broken").pairs,0);
    assert.equal(detect("stripes").nodes.length,0);
    assert.equal(detect("fork").nodes.length,1);
    assert.equal(detect("cross").nodes.length,1);
    assert.equal(detect("bend").components,1);
    assert.equal(detect("ring").cells.length,1);
    assert.equal(detect("ring").pairs,0);
    assert.equal(detect("noise").pairs,0);
  }
}
const hole=sample("blocks");
hole[63*128+60]=NaN;
assert.equal(network(hole,128,128).bright.pairs,0);
const missing=new Float32Array(128*128).fill(NaN);
assert.equal(network(missing,128,128).total,0);
assert.throws(()=>network(hole,127,128),/dimensions/);
const step=sample("flat");
step.fill(250,128*64);
for (const k of ["bright","dark"]) assert.equal(network(step,128,128)[k].pixels.length,0);
console.log("VALID network controls, polarity, masking, orientation and scale");
