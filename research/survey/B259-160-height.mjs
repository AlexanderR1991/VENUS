// node research/survey/B259-160-height.mjs > research/survey/B259-160-height.svg
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'

const report = JSON.parse(readFileSync(new URL('B259-160-water.json', import.meta.url), 'utf8'))
const {commonLongitude: span, nativeLevelM: levels, gelM} = report
const {columns, strips} = span
const primary = gelM.indexOf(span.primaryGELm), extra = gelM.indexOf(100)
assert.equal(span.primaryGELm, 310)
assert.equal(columns, 256)
assert.deepEqual(strips.map(t=>t.rows), [12, 13])
for(const t of strips) {
  assert.equal(t.valid, t.rows*columns)
  assert.equal(t.columnMaxM.length, columns)
  assert.equal(Math.max(...t.columnMaxM), t.maxM)
  assert.equal(t.dry[primary], 0)
  assert.equal(t.mask100.join('').split('+').length-1, t.dry[extra])
  assert.ok(t.mask100.every(row=>row.length===columns && /^[+.]+$/.test(row)))
}
const bg='#0c1822', ink='#f1f8fb', quiet='#b4cbd7', muted='#6f9cb2', gold='#ffbf65',
      wet='#21608a', series=['#80dfff','#e2b9ff']
const dec = n=>n.toFixed(2).replace('.',',')
const fmt = n=>String(n).replace(/(\d)(?=\d{3}$)/,'$1.')
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" width="1032" height="750" viewBox="0 0 1032 750" role="img" aria-labelledby="title desc">
<title id="title">Zwei benachbarte Streifen im Höhenvergleich</title>
<desc id="desc">Höhen aus dem Magellan-Raster bei 58 Grad Süd. Bei 310 m global verteilter Wassermenge liegen alle Zellmitten unter dem Pegel. Bei 100 m liegen im Osten 700 Zellmitten über dem Pegel.</desc>
<rect width="1032" height="750" fill="${bg}"/>
<g font-family="Arial, Liberation Sans, sans-serif">`]
function text(x,y,value,size=17,fill=ink,weight=400,anchor='start') {
  svg.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" font-weight="${weight}" fill="${fill}">${value}</text>`)
}
function rect(x,y,w,h,fill) {
  svg.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`)
}
const left=104, right=1000, dx=(right-left)/columns, dy=6.6, top=470
text(30,34,'MAGELLAN  /  GTDR     ·     256 GEMEINSAME SPALTEN     ·     57,26° BIS 58,35° S',15,quiet,700)
text(30,76,'Wie nah kommen die höchsten Stellen an den Pegel?',32,ink,700)
text(30,111,'Bei 310 m global verteilter Wassermenge liegen alle 6.400 Zellmitten unter dem Pegel.',20,quiet)
const y = h=>Math.round((306 - 0.166*h)*10)/10
for(const h of [0,levels[100],levels[310]]) {
  const high=h===levels[310], colour=high ? ink : h===0 ? muted : gold
  const label=h===0 ? '0 m' : dec(h)+' m'
  text(95,y(h)+6,label,16,colour,600,'end')
  svg.push(`<path d="M${left} ${y(h)}H${right}" fill="none" stroke="${colour}" stroke-width="1.25" ${high ? '' : 'stroke-dasharray="5 6"'}/>`)
}
for(const [i,t] of strips.entries()){
  const line=t.columnMaxM.map((h,col)=>(col?'L':'M')+(left+dx*(col+.5))+' '+y(h)).join('')
  svg.push(`<path d="${line}" fill="none" stroke="${series[i]}" stroke-width="2.4" stroke-linejoin="round"/>`)
  const start=left+i*425
  rect(start,144,26,3,series[i])
  text(start+37,151,t.job+'   ·   Maximum '+t.maxM+' m',17,series[i],600)
}
text(left,377,'Je Linie zählt die höchste Zellmitte jeder Spalte. Die Spitzen können in verschiedenen Reihen liegen.',17,quiet)
text(30,420,'Zusatzvergleich bei 100 m global verteilter Wassermenge',24,ink,700)
text(left,453,dec(span.westDeg)+'° O',16,quiet)
text(right,453,dec(span.eastDeg)+'° O',16,quiet,400,'end')
rect(left,top,columns*dx,25*dy,wet)
let offset=0
for(const [i,t] of strips.entries()){
  const start=top+offset*dy
  text(16,start+t.rows*dy/2+5,t.job,16,series[i],700)
  for(const [row,m] of t.mask100.entries()){
    for(const run of m.matchAll(/\++/g)){
      rect(left+dx*run.index,+(start+row*dy).toFixed(1),run[0].length*dx,dy,gold)
    }
  }
  offset+=t.rows
}
const border=top+strips[0].rows*dy
rect(left,border-.8,columns*dx,1.6,bg)
rect(left,658,16,16,gold)
text(left+26,672,'Über '+dec(levels[100])+' m',18,gold,600)
for(const [i,t] of strips.entries()){
  text(323+i*327,672,(i?'Süd':'Nord')+'   '+fmt(t.dry[extra])+' von '+fmt(t.valid)+'   ·   '+dec(100*t.dryShare[extra])+' %',18,series[i],600)
}
text(30,720,'Norden oben. Die Anteile zählen Zellmitten. Höhen beziehen sich auf einen Kugelradius von 6.051 km.',17,quiet)
svg.push('</g></svg>')
console.log(svg.join('\n'))
