// Recompute the predeclared comparison from the sealed point tables, without images.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const batches = ['B193-104', 'B194-104', 'B195-104', 'B180-048']
const read = job => JSON.parse(readFileSync(new URL('../review/runs/matrix/' + job + '.json', import.meta.url), 'utf8'))
const filterStable = a => a.near.raw === 4 && a.near.gauss === 4
const extended = a => filterStable(a) && a.sides.some(pair => pair && pair.every(n => n >= 2))
const vertical = n => a => a.step[0] === 0 && a.step[1] === n
const count = a => [a.length, a.filter(filterStable).length, a.filter(extended).length]

function summarize(batch, look) {
  const views = batch.views.filter(v => v.look === look)
  const anchors = views.flatMap(v => v.anchors.map(a => ({ id: v.window, ...a })))
  return {
    job: batch.job, look, images: views.length,
    eligible: views.reduce((n, v) => n + v.eligibleCentres, 0),
    all: count(anchors),
    vertical: Object.fromEntries([5, 6, 7].map(n => [n, count(anchors.filter(vertical(n)))])),
    squares: views.reduce((n, v) => n + v.squares.length, 0),
    examples: anchors.filter(extended)
  }
}
const tables = batches.map(read)
for (const [i, batch] of tables.entries()) {
  assert.equal(batch.job, batches[i])
  assert.equal(batch.method, tables[0].method)
  assert.equal(batch.views.filter(v => v.look === 'Left').length, 8)
  assert.equal(new Set(batch.views.map(v => v.sha256)).size, batch.views.length)
}
const rows = tables.flatMap(t => [...new Set(t.views.map(v => v.look))].map(look => summarize(t, look)))
const left = rows.filter(r => r.look === 'Left')
assert.deepEqual(left.slice(1).map(r => r.all), [[60, 14, 3], [65, 12, 0], [36, 8, 1]])
console.log(JSON.stringify({ method: tables[0].method, addedAreaKm2: 0,
  columns: ['mean3', 'alsoRawAndGaussNear', 'alsoTwoParallelsOnSameSide'],
  northPredictionMet: left[0].all[2] > 0, rows }, null, 2))
