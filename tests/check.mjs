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
