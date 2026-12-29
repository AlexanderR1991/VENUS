import assert from "node:assert/strict";
import {sunProjection, plateauFit} from "../site/sun-model.js";

function near(actual, expected) {
  assert.ok(Math.abs(actual-expected) < 1e-8, `${actual} ≠ ${expected}`);
}
const section = sunProjection(0), plan = sunProjection(90);
near(section.projected,Math.hypot(.02,.06));
near(plan.projected,Math.hypot(.02,11.44));
near(section.spatial,Math.hypot(.02,.06,11.44));
assert.equal((section.projected*100).toFixed(1),"6.3");
assert.equal(plan.spatial.toFixed(2),"11.44");
for (let deg=0; deg<=90; deg++) {
  const view = sunProjection(deg);
  const a = deg*Math.PI/180;
  const hidden = 11.44*Math.cos(a)-.06*Math.sin(a);
  near(view.y,.02);
  near(view.spatial,section.spatial);
  near(Math.hypot(view.projected,hidden),section.spatial);
}
for (const invalid of [-1, 91, Infinity, NaN, "0"]) assert.throws(()=>sunProjection(invalid),RangeError);

// Independent values from the cross-product altitude and atan2 of the two axes.
for (const [i, miss, angle] of [[0,.4459128014,92.9218425366],[1,2.1754797618,94.166738534],[2,14.4002287235,89.1946183653]]) {
  const fit = plateauFit(i);
  near(fit.miss,miss);
  near(fit.skyAngle,12.0859403249);
  near(fit.siteAngle,angle);
}
for (const invalid of [-1, 3, 1.5, NaN]) assert.throws(()=>plateauFit(invalid),RangeError);
console.log("Sun model · 91 projections and three triangle fits verified");
