// node research/survey/B036-056-height.mjs > research/survey/B036-056-height.svg
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const report = JSON.parse(readFileSync(new URL('B036-056-water.json', import.meta.url), 'utf8'))
const { windows, nativeLevelM, primaryGELm, summary } = report
const water = nativeLevelM[primaryGELm]
const low = summary.native.minM
const fmt = value => String(Math.round(value)).replace(/(\d)(?=\d{3}$)/, '$1.')
const y = value => +(146 + (4500-value)*.089).toFixed(3)
const colour = { bg:'#0d171f', ink:'#f1f6fc', sub:'#b7c8d6', range:'#87aabc',
  warm:'#ffc06a', line:'#304452', level:'#74cfff' }
assert.equal(primaryGELm, 700)
assert.equal(windows.length, 8)
assert.equal(windows.find(w=>w.native.minM===low)?.id, 'V036-062')
assert.equal(Math.round(low-water),607)
const title = 'Der tiefste Rasterpunkt liegt ' + fmt(low-water) + ' m über dem Pegel'
const desc = windows.map(w=>w.id+' von '+fmt(w.native.minM)+' bis '+fmt(w.native.maxM)+
  ' m, niedrigste Planprobe '+fmt(w.probes.minM)+' m.').join(' ')
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" width="800" height="520" viewBox="0 0 800 520" role="img" aria-labelledby="title desc">
<title id="title">${title}</title>
<desc id="desc">Höhen in acht Fenstern von West nach Ost. Modellpegel bei 700 m globaler Wasserschicht rund ${fmt(water)} m. ${desc}</desc>
<rect width="800" height="520" fill="${colour.bg}"/>
<g font-family="Arial, Liberation Sans, sans-serif" font-variant-numeric="tabular-nums">`]
function label(x, y, text, size, fill=colour.ink, anchor='start', weight=400) {
  svg.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" font-weight="${weight}" fill="${fill}">${text}</text>`)
}
function line(x1, y1, x2, y2, stroke, width=1) {
  svg.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}"/>`)
}
function probe(x, y) {
  svg.push(`<circle cx="${x}" cy="${y}" r="5" fill="${colour.bg}" stroke="${colour.ink}" stroke-width="2.5"/>`)
}
label(25,28,'MAGELLAN   /   B036-056      ·      64° N      ·      WEST → OST',13,colour.sub,'start',700)
label(24,62,title,28,colour.ink,'start',700)
line(32,83,32,102,colour.range,12)
label(49,98,'Tiefster bis höchster Wert im Originalraster',16)
probe(422,92)
label(439,98,'Niedrigste der neun Planproben',16)
label(24,128,'Höhe in Metern über der Referenzkugel mit 6.051 km Radius',14,colour.sub)
for(let z=2000;z<=4500;z+=500) {
  line(69,y(z),777,y(z),colour.line)
  label(58,y(z)+5,fmt(z),14,colour.sub,'end')
}
const base = y(water)
svg.push(`<rect x="69" y="${base}" width="708" height="33" fill="#133249"/>`)
line(69,base,777,base,colour.level,2)
label(81,base+22,`Modellpegel bei ${primaryGELm} m globaler Wasserschicht`,16,colour.level)
label(763,base+22,fmt(water)+' m',17,colour.level,'end',700)

windows.forEach((w,i)=>{
  const {minM,maxM,valid} = w.native
  assert.equal(w.id,'V036-0'+(56+i))
  assert.ok(valid && minM>water && maxM<=4500 && w.probes.valid===9)
  const mark = minM === low
  const x = 113+i*88, cx = x-7, top=y(maxM), bottom=y(minM)
  const c = mark ? colour.warm : colour.range
  line(cx,top,cx,bottom,c,16)
  probe(x+15,y(w.probes.minM))
  label(cx,top-9,fmt(maxM),14,colour.ink,'middle',700)
  label(x,474,w.id,15,mark?c:colour.ink,'middle',mark?700:400)
  if (!mark) {
    if (i===windows.length-1) label(cx+14,bottom+5,fmt(minM),14,colour.ink,'start',700)
    else label(cx,bottom+20,fmt(minM),14,colour.ink,'middle',700)
    return
  }
  label(cx-18,bottom+5,fmt(minM)+' m',17,c,'end',700)
  label(x+28,y(w.probes.minM)+4,fmt(w.probes.minM)+' m',15)
  line(cx,bottom,cx,base,c,1.5)
  for(const yy of [bottom,base]) line(cx-8,yy,cx+8,yy,c,2)
  label(cx+14,(bottom+base)/2+6,fmt(minM-water)+' m',19,c,'start',700)
})
label(24,506,'GTDR v2 · 8.192 × 4.096 Zellen im Originalraster, 2.048 × 1.024 im Planungsraster',14,colour.sub)
console.log(svg.join('\n')+'\n</g>\n</svg>')
