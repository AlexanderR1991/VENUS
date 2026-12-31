import assert from "node:assert/strict";
import fs from "node:fs";
import {compare,places} from "../site/jpl-comparison.mjs";
import {mosaics} from "../site/midr-index.mjs";

const {rows}=JSON.parse(fs.readFileSync("site/media/radar/gallery.json","utf8"));
assert.equal(new Set(mosaics.map(([id])=>id)).size,mosaics.length);
function check(point){
  const found=compare(point);
  assert(found);
  for(const image of [found.map,...found.matches]){
    assert(image.x>=0 && image.x<=1 && image.y>=0 && image.y<=1);
  }
  for(const image of [found.map,found.region].filter(Boolean)){
    assert(fs.existsSync("site/"+image.src),image.src);
    assert(/^https:\/\/(www\.jpl|science)\.nasa\.gov\//.test(image.url));
  }
  for(const item of found.matches){
    assert(item.url.endsWith("/"+(item.metres===150?"fmidr":"cmidr")+"/"+item.id+"_brw.jpg"));
  }
  return found;
}
let covered=0,fine=0,regional=0;
for(const {centre:[lat,lon],side,window} of rows){
  const result=check({lat,lon,side,window});
  if(result.matches.length) covered++;
  if(result.matches[0]?.metres===150) fine++;
  if(result.region) regional++;
}
assert.equal(places.length,10);
const samples=places.map(([lat,lon])=>check({lat,lon}));
assert(samples.every(result=>result.matches.length>0));
assert.equal(samples[2].region.id,"PIA00086");
assert.equal(samples[2].matches[0].id,"fmidr_27s339_1");
assert.equal(samples[3].region.id,"PIA00234");
assert.equal(samples[4].region.id,"PIA00093");
assert.equal(check({lat:0,lon:240}).map.x,0);
assert.equal(check({lat:0,lon:60}).map.id,"PIA00256");
assert.deepEqual(check({lat:0,lon:-1}),check({lat:0,lon:359}));
assert.equal(check({lat:90,lon:0}).map.y,0);
assert.equal(check({lat:-90,lon:0}).map.y,1);
assert.equal(compare({lat:null,lon:0}),null);
assert.equal(compare({lat:92,lon:0}),null);
assert.equal(compare({lat:0,lon:Infinity}),null);
console.log("JPL",rows.length,"views,",regional,"regional,",covered,"MIDR,",fine,"F-MIDR");
