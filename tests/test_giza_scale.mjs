import assert from "node:assert/strict";
import {gizaGrid} from "../site/giza-scale.js";

// Independent reconstruction of the coarser levels that divide each other.
function verifyBlocks(coarse, fine, factor) {
  for (let j=0; j<coarse.rows; j++) for (let i=0; i<coarse.cols; i++) {
    let total = 0;
    for (let v=0; v<factor; v++) for (let u=0; u<factor; u++) {
      total += fine.cells[(j*factor+v)*fine.cols+i*factor+u];
    }
    assert.ok(Math.abs(coarse.cells[j*coarse.cols+i]-total/(factor*factor)) < 1e-10);
  }
}

const levels = [30,75,150,300].map(gizaGrid);
const peaks = [[120.4,36,25],[111.4,14,10],[100.8,1,4],[99.2,0,2]];
for (const [i,grid] of levels.entries()) {
  const size = [30,75,150,300][i];
  const [peak,col,row] = peaks[i];
  assert.equal(grid.cols*size,2100);
  assert.equal(grid.rows*size,1500);
  assert.equal(grid.cells.indexOf(grid.peak),row*grid.cols+col);
  assert.equal(+grid.peak.toFixed(1),peak);
  assert.ok(Math.abs(grid.cells.reduce((a,b)=>a+b)/grid.cells.length-57.64683771)<1e-8);
  assert.deepEqual(grid.centres.map(p=>[Math.round(p.x),Math.round(p.y)]),[[1365,375],[1031,729],[792,1115]]);
  console.log("Giza",size,"m",grid.cols,"×",grid.rows,"cells, maximum",peak,"m");
}
verifyBlocks(levels[2],levels[0],5);
verifyBlocks(levels[2],levels[1],2);
verifyBlocks(levels[3],levels[2],2);
assert.throws(()=>gizaGrid(0), RangeError);
assert.throws(()=>gizaGrid(60), RangeError);
