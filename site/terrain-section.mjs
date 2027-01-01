// Planar kilometres on the local FMAP grid. East = +x, south = +y.
// All heights are GTDR samples. Radar brightness is deliberately not an input.
export const offsets = [-10,-5,0,5,10];
export const ovda = 'V151-240';
export function preset(row) {
  // Common left-look anchor for both Ovda views. The independent right-look
  // annotation lies ~3.56 km away and must not move this comparison.
  const point = row.window===ovda ? [249,713] : row.point;
  return {u:(point?.[0]??500)/1000, v:(point?.[1]??500)/1000,
    bearing:row.window===ovda ? 150 : 90, length:20, shift:0};
}

export function section(model, config) {
  const {width:w,depth:h}=model;
  const {u,v,bearing,length,shift}=config;
  const rad=bearing*Math.PI/180;
  const dx=Math.sin(rad), dy=-Math.cos(rad);
  const x=u*w+shift*dy, y=v*h-shift*dx;
  const point=(along,across=0)=>[(x+dx*along+dy*across)/w,(y+dy*along-dx*across)/h];
  const inside=([a,b])=>a>=0 && a<=1 && b>=0 && b<=1;
  function sample(along,across){
    const uv=point(along,across);
    return inside(uv)?model.height(...uv):NaN;
  }
  // 250 m is a drawing interval, not the spacing or accuracy of the instrument.
  const steps=length*4;
  const lines=offsets.map(offset=>{
    const z=Array.from({length:steps+1},(_,i)=>sample(i/4-length/2,offset));
    const a=z[0],mid=z[steps/2],b=z[steps];
    const complete=z.every(Number.isFinite);
    const delta=complete?(Math.round(b-a)||0):null;
    const shape=!complete?'gap':Math.round(mid)<Math.round(Math.min(a,b))?'low':
      Math.round(mid)>Math.round(Math.max(a,b))?'high':delta===0?'level':delta>0?'up':'down';
    return {offset,z,a,mid,b,delta,shape,complete};
  });
  const primary=lines[2], nearby=lines.filter(l=>l.offset!==0 && l.complete);
  const same=primary.complete?nearby.filter(l=>l.shape===primary.shape).length:null;
  return {point,dx,dy,length,lines,primary,same,available:nearby.length,
    start:point(-length/2),end:point(length/2),center:point(0)};
}

// A shifted midpoint must stay in the window. Cuts may end outside it.
// Those segments stay unknown and do not enter the comparison.
export function shiftLimits(m,c) {
  const r=c.bearing*Math.PI/180;
  let lo=-10,hi=10;
  for(const [u,size,d] of [[c.u,m.width,-Math.cos(r)],[c.v,m.depth,-Math.sin(r)]]){
    if(Math.abs(d)<1e-10) continue;
    const a=-u*size/d,b=(1-u)*size/d;
    lo=Math.max(lo,Math.min(a,b));
    hi=Math.min(hi,Math.max(a,b));
  }
  return [Math.ceil(lo*2)/2||0,Math.floor(hi*2)/2||0];
}
