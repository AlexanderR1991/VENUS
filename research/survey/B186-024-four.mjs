// Reproduce the figure from the fixed FMAP samples. No resampling between panels.
import { readFileSync } from 'node:fs'
const data = JSON.parse(readFileSync(new URL('B186-024-four.json', import.meta.url), 'utf8'))
function chart(report) {
  const data = report.example
  if (data.window !== 'V186-024' || data.look !== 'Left' || data.step.join() !== '5,0' || data.side !== -1) throw Error('different example')
  const rows = [0,1,2,3].map(i=>data.points.slice(4*i,4*i+4))
  const matches = (p,strict) => strict ? Object.values(p.near).every(Boolean) : p.near.mean3
  const caption = strict => rows.map(row=>row.filter(p=>matches(p, strict)).length).join(' → ') + '   ·   von unten nach oben'
  function raster(grid) {
    const paths = new Map()
    grid.forEach((row, y) => row.forEach((value, x) => {
      const color = value.toString(16).padStart(2, '0').repeat(3)
      paths.set(color, (paths.get(color) || '') + 'M' + (8*x) + ' ' + (8*y) + 'h8v8h-8z')
    }))
    return [...paths].map(([color,d]) => '<path fill="#'+color+'" d="'+d+'"/>').join('')
  }
  const cyan = '#71f4ec', amber = '#ffd083', dim = '#a6b3be'
  function circles(strict) {
    return rows.map((row, i) => row.map(p => {
      const x = 8*(p.x-data.origin[0])+4, y = 8*(p.y-data.origin[1])+4
      const ok = matches(p,strict)
      const dash = i === 3 ? ' stroke-dasharray="5 3"' : ''
      return '<g transform="translate('+x+' '+y+')" fill="none"'+dash+'>' +
        '<circle r="12" stroke="#101720" stroke-width="5"/><circle r="12" stroke="'+(ok?cyan:amber)+'" stroke-width="2.6"/>' +
        (ok ? '' : '<path d="M-5 -5L5 5M-5 5L5 -5" stroke="'+amber+'" stroke-width="2.4" stroke-dasharray="none"/>') + '</g>'
    }).join('')).join('')
  }
  const a = raster(data.raw), b = raster(data.mean3)
  const panels = [
    ['01   Ungeglättetes Raster', a, '48 × 48 Pixel  ·  3,60 km je Seite'],
    ['02   Mittel über 3 × 3 Pixel', b + circles(false), caption(false)],
    ['03   Abgleich aller drei Filter', b + circles(true), caption(true)]
  ]
  return '<svg xmlns="http://www.w3.org/2000/svg" width="1248" height="625" viewBox="0 0 1248 625">' +
    '<title>V186-024 · Was bleibt in der vierten Reihe?</title>' +
    '<desc>Alle drei Felder zeigen dieselbe Stelle. Von unten nach oben liegen im Mittel vier, drei, zwei und eine helle Spitze nahe den Sollplätzen. In allen drei Filtern passen vier, eine, eine und keine.</desc>' +
    '<rect width="1248" height="625" fill="#10171e"/><g font-family="Arial, sans-serif" fill="#f3f6fa">' +
    '<text x="32" y="37" font-size="16" letter-spacing="2" fill="'+cyan+'">VENUS   /   MAGELLAN     ·     V186-024     ·     LINKSBLICK</text>' +
    '<text x="32" y="85" font-size="36" font-weight="700">Was bleibt in der vierten Reihe?</text>' +
    panels.map(([title,img,caption], i) => '<g transform="translate('+(32+i*400)+' 151)">' +
      '<text y="-18" font-size="21" font-weight="600">'+title+'</text>'+img+
      '<text y="413" font-size="19" fill="'+(i===0?dim:cyan)+'">'+caption+'</text></g>').join('') +
    '<path d="M32 577H1216" stroke="#42515c"/>' +
    '<circle cx="42" cy="598" r="8" stroke="'+cyan+'" stroke-width="2" fill="none"/>' +
    '<text x="64" y="604" font-size="18">Spitze innerhalb ±1 Pixel je Achse</text>' +
    '<text x="390" y="604" font-size="18" fill="'+amber+'">⊗  Kein Treffer</text>' +
    '<text x="570" y="604" font-size="18">Gestrichelt · vierte Reihe</text>' +
    '<text x="1216" y="604" text-anchor="end" font-size="18" fill="'+dim+'">Sollabstand 375 m  ·  Raster 75 m</text></g></svg>\n'
}
process.stdout.write(chart(data))
