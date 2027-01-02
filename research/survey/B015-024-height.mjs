// node research/survey/B015-024-height.mjs > research/survey/B015-024-height.svg
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const report = JSON.parse(readFileSync(new URL('B015-024-water.json', import.meta.url), 'utf8'))
const {windows, boundary, primaryGELm, nativeLevelM, comparisonLevelM} = report
const view = windows.find(w=>w.id===boundary.window)
const [row,col] = boundary.firstRowCol, [rows,cols] = boundary.shape
const at = report.gelM.indexOf(primaryGELm)
const level = nativeLevelM[primaryGELm], plan = comparisonLevelM[primaryGELm]
const dry = grid=>grid.valid-grid.wet[at]
const fmt = value=>String(Math.round(value)).replace(/(\d)(?=\d{3}$)/,'$1.')
const precise = value=>fmt(Math.floor(value))+','+value.toFixed(2).split('.')[1]
const above = boundary.dryRowColHeightM
assert.equal(primaryGELm, 700)
assert.equal(boundary.gelM, primaryGELm)
assert.equal(view.id,'V015-025')
assert.deepEqual([rows,cols],[12,100])
assert.equal(view.native.valid, rows*cols)
assert.equal(dry(view.native), above.length)
assert.equal(new Set(above.map(([r,c])=>r*8192+c)).size, above.length)
assert.equal(above.filter(v=>v[2]>=plan).length, boundary.dryAtComparisonLevel)
assert.ok(above.every(([r,c,h])=>r>=row && r<row+3 && c>=col+90 && c<col+cols && h>=level))
assert.ok(windows.every(w=>!w.probes.missing && !w.comparison.missing && !w.native.missing))

const colour = {bg:'#0c1822', ink:'#f1f8fb', quiet:'#b4cbd7', muted:'#6f9cb2', grid:'#112d41',
  wet:'#21608a', highlight:'#ffbf65', edge:'#ff9363', card:'#1c2b34', blue:'#8ed5ff'}
const title = above.length+' Zellmitten liegen im Nordosten über dem Pegel'
const desc = 'V015-025 im Modell mit '+primaryGELm+' m global verteilter Wassermenge. '+
  'Alle neun Planproben liegen unter dem Pegel. Im feineren Raster liegen oben rechts '+
  above.length+' der '+fmt(view.native.valid)+' Zellmitten darüber.'
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" width="920" height="646" viewBox="0 0 920 646" role="img" aria-labelledby="title desc">
<title id="title">${title}</title>
<desc id="desc">${desc}</desc>
<g font-family="Arial, Liberation Sans, sans-serif">`]
function rect(x,y,width,height,fill){
  svg.push(`<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="${fill}"/>`)
}
function label(x,y,text,size,fill=colour.ink,weight=400,anchor='start'){
  svg.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" font-weight="${weight}" fill="${fill}">${text}</text>`)
}
function probe(x,y){
  svg.push(`<circle cx="${x}" cy="${y}" r="6" fill="${colour.grid}" stroke="${colour.ink}" stroke-width="2.5"/>`)
}
rect(0,0,920,646,colour.bg)
label(28,30,'MAGELLAN     /     V015-025     ·     75,55° N     ·     NORDEN OBEN',14,colour.quiet,700)
label(28,68,title,32,colour.ink,700)
label(28,96,`Modell mit ${primaryGELm} m global verteilter Wassermenge`,18,colour.quiet)
const left=28, top=123, sx=6, sy=24
rect(left,top,cols*sx,rows*sy,colour.wet)
for(const [r,c,h] of above){
  rect(left+(c-col)*sx,top+(r-row)*sy,sx,sy,h>=plan?colour.highlight:colour.edge)
}
for(let c=1;c<cols;c++) rect(left+c*sx-.3,top,.6,rows*sy,colour.grid)
for(let r=1;r<rows;r++) rect(left,top+r*sy-.4,cols*sx,.8,colour.grid)
// Align the actual coarse-cell centres with the edges of the 4× finer grid.
for(const r of view.probeRows) for(const c of view.probeCols){
  const u=(c+.5)*4-col, v=(r+.5)*4-row
  assert.ok(u>0 && u<cols && v>0 && v<rows)
  probe(left+u*sx,top+v*sy)
}
label(655,145,'Originalraster',19,colour.ink,700)
label(655,170,`Modellpegel ${precise(level)} m`,17,colour.quiet)
rect(655,191,15,15,colour.highlight)
label(681,205,`${above.length} darüber`,17,colour.ink,700)
rect(655,219,15,15,colour.wet)
label(681,233,`${fmt(view.native.wet[at])} darunter`,17)
probe(662.5,255)
label(681,261,'9 Planproben',17)
rect(655,285,234,1,colour.muted)
rect(655,305,15,15,colour.edge)
label(681,319,'Ein Grenzfall',17,colour.edge,700)
const marginal=above.filter(v=>v[2]<plan)
assert.equal(marginal.length,1)
label(655,348,`Beim Planpegel von`,16)
label(655,371,`${precise(plan)} m liegt der Punkt`,16)
label(655,394,`auf ${fmt(marginal[0][2])} m knapp darunter.`,16)
label(28,435,'Rasterabstand vor Ort etwa 1,16 km von West nach Ost und 4,64 km von Nord nach Süd.',15,colour.quiet)

label(28,477,'Werte über dem jeweiligen Pegel',21,colour.ink,700)
label(890,477,'Anzahl / gültige Werte',15,colour.quiet,400,'end')
const stages=[['probes','Planproben'],['comparison','Planungsraster'],['native','Originalraster']]
windows.forEach((w,i)=>{
  const x=217+i*90, marked=w.id===view.id
  if(marked) rect(x-44,491,88,116,colour.card)
  const ink=marked?colour.highlight:colour.quiet
  label(x,511,w.id,15,ink,700,'middle')
  stages.forEach(([key],j)=>{
    const grid=w[key]
    label(x,544+j*27,fmt(dry(grid))+'/'+fmt(grid.valid),15,marked?ink:colour.ink,marked?700:400,'middle')
  })
})
rect(28,521,863,1,colour.muted)
stages.forEach(([,name],j)=>label(28,544+j*27,name,16,colour.quiet))
label(28,630,`Planpegel ${precise(plan)} m, Pegel im Originalraster ${precise(level)} m. Höhen über dem Bezugsradius von 6.051 km.`,15,colour.quiet)
console.log(svg.join('\n')+'\n</g>\n</svg>')
