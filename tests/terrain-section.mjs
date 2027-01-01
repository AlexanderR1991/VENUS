import assert from 'node:assert/strict';
import {readFileSync as file} from 'node:fs';
import {inflateSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {terrain} from '../site/terrain-model.mjs';
import {section, preset, shiftLimits} from '../site/terrain-section.mjs';

const model={width:100,depth:60,height:(u,v)=>100*u+60*v};
const base=preset({window:'synthetic'});
const sample=(height,options={})=>section({...model,height},{...base,...options});
assert.equal(section(model,base).primary.delta,20);
assert.equal(section(model,{...base,bearing:0}).primary.delta,-20);
assert.equal(section(model,{...base,bearing:180}).primary.delta,20);
assert.equal(sample(u=>Math.abs(u-.5)*100).primary.shape,'low');
assert.equal(sample(u=>-Math.abs(u-.5)*100).primary.shape,'high');
assert.equal(sample(()=>0).primary.shape,'level');
assert.equal(sample(u=>u>.44&&u<.46?NaN:100*u).primary.shape,'gap');
assert.equal(sample(()=>NaN).same,null);
assert.equal(sample(()=>NaN).available,0);
assert.deepEqual(shiftLimits(model,{...base,v:0}),[-10,0]);
assert.deepEqual(shiftLimits(model,{...base,bearing:180,u:0}),[0,10]);
assert.equal(section(model,{...base,u:.01}).primary.delta,null);
assert.deepEqual(section(model,{...base,shift:6}).center,[.5,.4]);
assert.equal(section(model,{...base,length:40}).primary.delta,40);

const read=name=>JSON.parse(file('site/media/'+name+'.json'));
const {rows}=read('radar/gallery'), {windows}=read('radar/footprints');
const {source,blocks}=read('gtdr-v2/manifest');
const decoded=new Map();
function height(i,j){
  const block=Math.floor(j/512);
  if(!decoded.has(block)){
    const bytes=file('site/media/gtdr-v2/'+block+'.bin');
    assert.equal(createHash('sha256').update(bytes).digest('hex'),blocks[block].sha256);
    const raw=inflateSync(bytes);
    assert.equal(raw.length,2*8192*512);
    const data=new Int16Array(8192*512);
    for(let k=0;k<data.length;k++) data[k]=raw.readInt16LE(2*k)+(k%8192?data[k-1]:0);
    decoded.set(block,data);
  }
  return decoded.get(block)[(j%512)*8192+i];
}
const boxes=new Map(windows.map(w=>[w.id,w]));
const results={}, summary={};
let ovda;
for(const row of rows){
  const m=terrain(boxes.get(row.window),height);
  const c=preset(row);
  const {primary,lines,available,same}=section(m,c);
  assert.ok(c.u>=0 && c.u<=1 && c.v>=0 && c.v<=1);
  assert.ok(available<=4 && (same===null||same<=available));
  assert.equal(primary.complete,primary.delta!==null);
  for(const bearing of [0,45,90,135,150,180]){
    for(const shift of shiftLimits(m,{...c,bearing})){
      const q=section(m,{...c,bearing,shift});
      assert.ok(q.center.every(v=>v>=-1e-10 && v<=1+1e-10));
    }
  }
  summary[primary.shape]=(summary[primary.shape]||0)+1;
  results[row.id]=[primary.shape,primary.delta,same,available];
  if(row.window==='V151-240'){
    ovda={window:row.window,bearing:c.bearing,anchor:[c.u,c.v],stepKm:5,
      profileM:primary.z.filter((_,i)=>i%20===0).map(Math.round),deltaM:lines.map(l=>l.delta)};
    assert.equal(primary.shape,'up');
    assert.deepEqual(lines.map(l=>l.delta),[58,80,91,115,126]);
    assert.deepEqual(primary.z.filter((_,i)=>i%20===0).map(Math.round),[3310,3326,3344,3369,3401]);
  }
}
assert.deepEqual(results['483ac63a32a680c4'], results['0fa80c33aced35eb']);
const run={version:1,source,windowCount:new Set(rows.map(r=>r.window)).size,views:rows.length,
  summary,columns:['threePointPattern','endMinusStartM','matchingOffsets','completeOffsets'],
  lengthKm:20,offsetsKm:[-10,-5,5,10],defaultBearing:90,
  ovda,results};
if(process.argv.includes('--report')) console.log(JSON.stringify(run));
else {
  const frozen=JSON.parse(file('research/review/runs/echo/sections-1-B062-016.json'));
  assert.equal(frozen.source,source);
  for(const [id,result] of Object.entries(frozen.results)) assert.deepEqual(results[id],result,id);
  if(rows.length===frozen.views) assert.deepEqual(run,frozen);
  console.log('GTDR SECTIONS',rows.length,'views',run.windowCount,'windows',summary);
}
