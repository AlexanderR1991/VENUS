import fs from 'node:fs'
import assert from 'node:assert/strict'
const read=f=>fs.readFileSync(f,'utf8')
const sites=JSON.parse(read('atlas/registered.json'))
const source=JSON.parse(read('atlas/locations.json'))
const js=read('viewer/globe.js')
new Function(js)
assert.equal(sites.length,source.length)
assert.equal(new Set(sites.map(s=>s.id)).size,sites.length)
const wrap=a=>((a+180)%360+360)%360-180
const D=Math.PI*6051000/180
const {transform}=JSON.parse(read('atlas/sources.json')).Left
for (const [i,s] of sites.entries()){
  const {tile:t,gtdr_m,comparison,...loc}=s
  assert.deepEqual(loc,source[i])
  assert(Number.isInteger(gtdr_m))
  const [x,y,w,h]=t.window
  const raw=fs.readFileSync('atlas/tiles/'+t.stem+'.png')
  assert.equal(raw.readUInt32BE(16),w)
  assert.equal(raw.readUInt32BE(20),h)
  assert.equal(raw[24],8)
  assert(t.valid>0 && t.valid<=w*h)
  assert(t.west<wrap(s.lon)&&t.east>wrap(s.lon)&&t.north>s.lat&&t.south<s.lat)
  assert(Math.abs(t.west*D-transform[2]-x*75)<.001)
  assert(Math.abs(t.north*D-transform[5]+y*75)<.001)
  assert(Math.abs((t.east-t.west)*D-w*75)<.001)
  assert(Math.abs((t.north-t.south)*D-h*75)<.001)
  assert(fs.statSync('atlas/scenes/'+s.id+'.jpg').size>10000)
}
assert(fs.statSync('models/VENUS-01.blend').size>1e7)
console.log('VALID FMAP windows, source coordinates, PNG sizes, scenes, packed globe')

const rows=JSON.parse(read('research/results.json'))
const stability=JSON.parse(read('research/stability.json'))
const pairs=JSON.parse(read('research/pairs.json'))
const external=JSON.parse(read('research/holdout.json'))
assert.equal(rows.length,sites.length*8)
assert.equal(stability.length,rows.filter(r=>r.primary).length)
assert.equal(new Set(rows.map(r=>r.id)).size,rows.length)
for (const pair of pairs) {
  const d=stability.find(x=>x.id===pair.id)
  assert(d.left.alternate_passed && d.second_left.alternate_passed)
  const pass=rs=>rs[0]<0 && rs[1]>0 && rs[2]<0 && rs[3]>0
  const joint=d.left.subfield_r.filter((v,i)=>pass(v)&&pass(d.second_left.subfield_r[i])).length
  if(![...d.left.subfield_r,...d.second_left.subfield_r].flat().includes(0))assert.equal(joint,pair.joint)
}
for (const [i,t] of external.entries()){
  assert.equal(t.target,pairs[i].id)
  const v=rows.find(x=>x.id===t.target)
  assert.deepEqual(t.fixed,[v.primary,v.secondary])
  assert.equal(t.panels.length,4)
  const [x,y,w,h]=sites.find(s=>s.id===t.target.slice(0,8)).tile.window
  const [a,b,c,d]=t.window
  assert(b+d<=y-64||b>=y+h+64)
  const image=fs.readFileSync('research/'+t.target+'-external.png')
  assert.equal(image.readUInt32BE(16),c)
  assert.equal(image.readUInt32BE(20),d)
}
assert(fs.statSync('VENUS-01.html').size>10000000)
console.log('VALID test panels, fixed shifts and nonoverlapping holdout windows')

await import('./network.mjs')
await import('./jpl.mjs')
await import('./terrain-section.mjs')
