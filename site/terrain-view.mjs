import {clamp} from './terrain-model.mjs';

// Orthographic terrain mesh in km with a depth buffer. Also works without WebGL.
export function mesh(model) {
  const {height,width,depth,min,max}=model;
  const nx=Math.ceil(width/1.05), ny=Math.ceil(depth/1.05);
  const pts=[], faces=[];
  for(let j=0;j<=ny;j++) for(let i=0;i<=nx;i++){
    const u=i/nx, v=j/ny, h=height(u,v);
    pts.push({u,v,h,x:(u-.5)*width,y:(v-.5)*depth});
    const k=pts.length-1;
    if(i && j) faces.push([k-nx-2,k-nx-1,k],[k-nx-2,k,k-1]);
  }
  // Shade from GTDR gradients alone. No radar values enter the geometry.
  for(let k=0;k<pts.length;k++){
    const p=pts[k];
    const get=i=>Number.isFinite(pts[i]?.h)?pts[i].h:p.h;
    const dx=(get(p.u===1?k:k+1)-get(p.u===0?k:k-1))*nx/width;
    const dy=(get(k+nx+1)-get(k-nx-1))*ny/depth;
    p.light=clamp(1+.36*Math.tanh((dx+.72*dy)/180),.6,1.4);
    p.level=clamp((p.h-min)/Math.max(1,max-min),0,1);
  }
  return {pts,faces};
}

export function paint(canvas, state, quick=false) {
  const {model:m, geometry, texture:t, camera, cut, cursor, mode, transfer, ink}=state;
  const {pts,faces}=geometry;
  const dpr=quick ? .76 : Math.min(devicePixelRatio,1.65);
  const w=Math.round(canvas.clientWidth*dpr), h=Math.round(canvas.clientHeight*dpr);
  if(!w||!h) return;
  if(canvas.width!==w) canvas.width=w;
  if(canvas.height!==h) canvas.height=h;
  const ctx=canvas.getContext('2d');
  const img=ctx.createImageData(w,h), px=img.data;
  const zbuffer=new Float32Array(w*h).fill(-Infinity), pick=new Int32Array(w*h);
  const {yaw,tilt,zoom,ex}=camera;
  const ca=Math.cos(yaw),sa=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);
  const mid=(m.min+m.max)/2, rise=ex*(m.max-m.min)/1000;
  const sx=Math.abs(ca)*m.width+Math.abs(sa)*m.depth;
  const sy=(Math.abs(sa)*m.width+Math.abs(ca)*m.depth)*st+ct*rise;
  const scale=zoom*Math.min(w*.90/sx,h*.81/Math.max(sy,1));
  // Follow the original pick when zooming. Keep the centre inside the map
  // by at least half the visible span, even for a pick close to the rim.
  const inset=Math.min(.5,.5/zoom);
  const offsetX=state.focus ? (clamp(state.focus[0],inset,1-inset)-.5)*m.width : 0;
  const offsetY=state.focus ? (clamp(state.focus[1],inset,1-inset)-.5)*m.depth : 0;
  for (const p of pts) {
    const x0=p.x-offsetX,y0=p.y-offsetY;
    const y=sa*x0+ca*y0, z=(p.h-mid)*ex/1000;
    p.X=w/2+scale*(ca*x0-sa*y0);
    p.Y=h/2+scale*(st*y-ct*z);
    p.Z=ct*y+st*z;
  }
  const overlays=mode==='transfer' && transfer;
  const profileWidth=Math.max(.0014,1.05*dpr/(m.depth*scale));
  const transect=state.transect;
  const gridWidth=overlays?overlays[0].length:0;
  for(const [a,b,c] of faces){
    const A=pts[a],B=pts[b],C=pts[c];
    if(!Number.isFinite(A.Y+B.Y+C.Y)) continue;
    const dx1=B.X-A.X, dx2=C.X-A.X, dy1=B.Y-A.Y, dy2=C.Y-A.Y;
    const det=dx1*dy2-dx2*dy1;
    if(Math.abs(det)<.00001) continue;
    const left=Math.max(0,Math.ceil(Math.min(A.X,B.X,C.X)));
    const right=Math.min(w-1,Math.floor(Math.max(A.X,B.X,C.X)));
    const top=Math.max(0,Math.ceil(Math.min(A.Y,B.Y,C.Y)));
    const bottom=Math.min(h-1,Math.floor(Math.max(A.Y,B.Y,C.Y)));
    for(let y=top;y<=bottom;y++) for(let x=left;x<=right;x++){
      const b1=((x-A.X)*dy2-(y-A.Y)*dx2)/det;
      const b2=((y-A.Y)*dx1-(x-A.X)*dy1)/det, b0=1-b1-b2;
      if(Math.min(b0,b1,b2)<-1e-6) continue;
      const idx=y*w+x, z=A.Z*b0+B.Z*b1+C.Z*b2;
      if(z<=zbuffer[idx]) continue;
      zbuffer[idx]=z;
      const u=clamp(b0*A.u+b1*B.u+b2*C.u,0,.999999);
      const v=clamp(b0*A.v+b1*B.v+b2*C.v,0,.999999);
      pick[idx]=1+Math.round(u*10000)+10001*Math.round(v*10000);
      const i=idx*4, src=4*(Math.floor(v*t.h)*t.w+Math.floor(u*t.w));
      const l=b0*A.light+b1*B.light+b2*C.light;
      const f=b0*A.level+b1*B.level+b2*C.level;
      let red,green,blue;
      if(mode==='height'){
        red=(35+212*f)*l;green=(69+141*f)*l;blue=(94+56*f)*l;
      }else if(!t.data[src+3]){
        red=green=blue=(x+y)%11<2?60:19;
      }else{
        const g=t.data[src];
        const shade=mode==='radar'?1:l;
        red=(g*(.85+.22*f)+6)*shade;green=(g*.94+9)*shade;blue=(g*(1.07-.29*f)+10)*shade;
        if(mode==='radar') red=green=blue=g;
        if(overlays){
          const sign=overlays[Math.floor(v*overlays.length)][Math.floor(u*gridWidth)];
          if(sign==='+' || sign==='-'){
            red=g*.55+(sign==='+'?16:128);green=g*.55+(sign==='+'?112:70);blue=g*.55+(sign==='+'?124:20);
          }else if(sign===':'||sign==='?'){red*=.52;green*=.52;blue*=.52;}
        }
      }
      if(ink && t.data[src+3]){
        // The same texture coordinates and depth test as the radar surface.
        const k=4*(Math.floor(v*ink.height)*ink.width+Math.floor(u*ink.width));
        const a=ink.data[k+3]/255;
        if(a){
          red+=a*(ink.data[k]-red);
          green+=a*(ink.data[k+1]-green);
          blue+=a*(ink.data[k+2]-blue);
        }
      }
      if(state.foot){
        // Illustrative horizontal footprint diameter. Do not infer the original beam pattern.
        const d=Math.hypot((u-cursor)*m.width,(v-cut)*m.depth)-state.foot/2;
        if(Math.abs(d)*scale<1.6*dpr) {red=255;green=190;blue=105;}
        else if(d<0){red=red*.77+58;green=green*.77+37;blue=blue*.77+12;}
      }
      if(state.section){
        const east=(u-cursor)*m.width, south=(v-cut)*m.depth;
        const onLine=transect?
          Math.abs(east*transect.dy-south*transect.dx)<profileWidth*m.depth &&
          Math.abs(east*transect.dx+south*transect.dy)<=transect.length/2:
          Math.abs(v-cut)<profileWidth;
        if(onLine){red=84;green=246;blue=223;}
      }
      if(state.section && Math.hypot((u-cursor)*m.width,(v-cut)*m.depth)*scale<4*dpr){red=255;green=249;blue=215;}
      px[i]=red;px[i+1]=green;px[i+2]=blue;px[i+3]=255;
    }
  }
  ctx.putImageData(img,0,0);
  const unit=[1,2,5,10,20,50].filter(k=>k*scale<=w*.21).pop()||1;
  ctx.save();
  ctx.scale(dpr,dpr);
  ctx.strokeStyle='#e7e8e1';ctx.fillStyle='#e7e8e1';ctx.lineWidth=1.3;
  const end=20+unit*scale/dpr, base=h/dpr-18;
  ctx.beginPath();ctx.moveTo(20,base-5);ctx.lineTo(20,base);ctx.lineTo(end,base);ctx.lineTo(end,base-5);ctx.stroke();
  ctx.font='12px monospace';ctx.fillText(unit+' km',20,base-10);
  // North follows the map azimuth. Its projected direction is ambiguous at grazing tilt.
  const north=Math.atan2(sa,st*ca);
  ctx.translate(w/dpr-35,40);
  ctx.beginPath();ctx.arc(0,0,19,0,2*Math.PI);ctx.strokeStyle='#8c9ea8';ctx.stroke();
  ctx.rotate(north);ctx.beginPath();ctx.moveTo(0,-16);ctx.lineTo(5,9);ctx.lineTo(0,5);ctx.lineTo(-5,9);ctx.closePath();
  ctx.fillStyle='#79eadb';ctx.fill();ctx.rotate(-north);
  ctx.textAlign='center';ctx.fillText('N',26*Math.sin(north),4-26*Math.cos(north));
  ctx.restore();
  return (x,y)=>{
    const value=pick[Math.floor(y*dpr)*w+Math.floor(x*dpr)]-1;
    return value>=0 ? [(value%10001)/10000,Math.floor(value/10001)/10000] : null;
  };
}

export function profile(canvas,{model:m,cursor,cut},format) {
  const dpr=Math.min(devicePixelRatio,2);
  const w=canvas.clientWidth,h=canvas.clientHeight;
  canvas.width=w*dpr;canvas.height=h*dpr;
  const g=canvas.getContext('2d');g.scale(dpr,dpr);
  const points=Array.from({length:301},(_,i)=>m.height(i/300,cut));
  const valid=points.filter(Number.isFinite);
  const low=Math.min(...valid), high=Math.max(...valid);
  const X=u=>10+(w-20)*u, Y=z=>h-22-(h-38)*(z-low)/Math.max(high-low,1);
  g.font='11px monospace';g.fillStyle='#b9cacd';g.textAlign='center';
  for(let i=0;i<=4;i++){
    const x=X(i/4);
    g.strokeStyle='#27393f';g.beginPath();g.moveTo(x,8);g.lineTo(x,h-19);g.stroke();
    g.textAlign=i===0?'left':i===4?'right':'center';g.fillText(format(m.width*i/4,1),x,h-4);
  }
  g.lineWidth=2;g.strokeStyle='#78ebd8';g.beginPath();
  let open=false;
  points.forEach((v,i)=>{
    if(!Number.isFinite(v)){open=false;return;}
    if(open)g.lineTo(X(i/300),Y(v));else g.moveTo(X(i/300),Y(v));
    open=true;
  });
  g.stroke();
  g.strokeStyle='#ffcb95';g.lineWidth=1;g.beginPath();g.moveTo(X(cursor),6);g.lineTo(X(cursor),h-16);g.stroke();
  g.fillStyle='#ffca94';
  if(valid.length) {
    const z=m.height(cursor,cut);
    if(Number.isFinite(z)){g.beginPath();g.arc(X(cursor),Y(z),4,0,2*Math.PI);g.fill();}
  }
  return valid.length?[low,high]:null;
}
