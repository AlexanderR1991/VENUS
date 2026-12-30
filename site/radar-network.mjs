// Connected light or dark ridges on a scalar raster. No DOM, ground scale or interpretation.
const offsets = w => [-w, 1-w, 1, 1+w, w, w-1, -1, -1-w];

function smooth(a, w) {
  const b = new Float32Array(a.length), c = new Float32Array(a.length);
  for (let i=1; i<a.length-1; i++) b[i]=(a[i-1]+2*a[i]+a[i+1])/4;
  for (let i=w; i<a.length-w; i++) c[i]=(b[i-w]+2*b[i]+b[i+w])/4;
  return c;
}

// Lack of support, including a hole anywhere under a filter, vetoes the centre.
function support(a, w, h, radius) {
  const stride=w+1, sum=new Uint32Array(stride*(h+1)), valid=new Uint8Array(a.length);
  for (let y=0; y<h; y++) {
    let count=0;
    for (let x=0; x<w; x++) {
      const k=y*stride+x+1;
      if (!Number.isFinite(a[y*w+x])) count++;
      sum[k+stride]=sum[k]+count;
    }
  }
  const span=radius*2+1;
  for (let y=radius; y<h-radius; y++) for (let x=radius; x<w-radius; x++) {
    const k=(y-radius)*stride+x-radius, j=k+stride*span;
    valid[y*w+x]=+(sum[j+span]-sum[j]===sum[k+span]-sum[k]);
  }
  return valid;
}

function contrast(a, w, valid) {
  const f=smooth(smooth(a,w),w), hist=new Uint32Array(256);
  const bright=new Float32Array(a.length), dark=new Float32Array(a.length);
  const normals=[3,w+3,2*w+2,3*w+1,3*w,3*w-1,2*w-2,w-3];
  let total=0;
  for (let i=0; i<a.length; i++) if (valid[i]) {
    hist[Math.min(255,Math.round(Math.abs(a[i]-f[i])))]++;
    total++;
    for (const step of normals) {
      const l=f[i]-f[i-step], r=f[i]-f[i+step];
      bright[i]=Math.max(bright[i],Math.min(l,r));
      dark[i]=Math.max(dark[i],Math.min(-l,-r));
    }
  }
  let noise=0, left=total/2;
  while (left>hist[noise]) left-=hist[noise++];
  return {bright,dark,threshold:Math.max(7,noise*1.35),total};
}

// Zhang-Suen thinning. Vegetation, fractures and radar textures can all make graphs.
function thin(bits, w) {
  const d=offsets(w), remove=[];
  let changed;
  do {
    changed=false;
    for (let phase=0; phase<2; phase++) {
      for (let i=0; i<bits.length; i++) if (bits[i]) {
        let n=0, runs=0, prev=bits[i+d[7]];
        for (const step of d) {
          const next=bits[i+step];
          n+=next;
          if (!prev && next) runs++;
          prev=next;
        }
        if (n<2 || n>6 || runs!==1) continue;
        const N=bits[i-w], E=bits[i+1], S=bits[i+w], W=bits[i-1];
        if (phase ? N*E*W || N*S*W : N*E*S || E*S*W) continue;
        remove.push(i);
      }
      if (remove.length) changed=true;
      for (const i of remove) bits[i]=0;
      remove.length=0;
    }
  } while (changed);
}

// Count a diagonal only if neither intermediate pixel already connects the same pair.
function graph(bits, w) {
  const d=offsets(w);
  function adjacent(i) {
    const out=[];
    for (let j=0; j<8; j++) if (bits[i+d[j]]) {
      if ((j&1) && (bits[i+d[j-1]] || bits[i+d[(j+1)%8]])) continue;
      out.push(i+d[j]);
    }
    return out;
  }
  const prune=[];
  for (let i=0; i<bits.length; i++) if (bits[i] && adjacent(i).length===1) {
    const arm=[i];
    let last=-1, here=i;
    while (arm.length<=6) {
      const next=adjacent(here).filter(k=>k!==last);
      if (next.length!==1) {
        if (next.length>1) prune.push(...arm.slice(0,-1));
        break;
      }
      last=here;
      here=next[0];
      arm.push(here);
    }
  }
  for (const i of prune) bits[i]=0;
  const seen=new Uint8Array(bits.length), hubs=new Uint8Array(bits.length);
  const pixels=[], nodes=[];
  let components=0;
  for (let i=0; i<bits.length; i++) if (bits[i] && !seen[i]) {
    const group=[i];
    seen[i]=1;
    for (const p of group) {
      for (const step of d) if (bits[p+step] && !seen[p+step]) {
        seen[p+step]=1;
        group.push(p+step);
      }
    }
    if (group.length<18) {
      for (const p of group) bits[p]=0;
      continue;
    }
    components++;
    for (const p of group) {
      pixels.push(p);
      if (adjacent(p).length>=3) hubs[p]=1;
    }
  }
  // Merge touching branch pixels before reporting a junction.
  for (const i of pixels) if (hubs[i]) {
    const group=[i];
    hubs[i]=0;
    for (const p of group) for (const step of d) if (hubs[p+step]) {
      hubs[p+step]=0;
      group.push(p+step);
    }
    nodes.push(i);
  }
  return {pixels,nodes,components};
}

// Four-connected faces, with no shape or spacing assumption. Exclude masked interiors.
function faces(bits, w, valid, pixels) {
  const labels=new Int32Array(bits.length), queue=new Int32Array(bits.length);
  const d=[1,-1,w,-w], cells=[];
  for (let i=0; i<bits.length; i++) if (valid[i] && !bits[i] && !labels[i]) {
    let n=1, closed=true;
    labels[i]=-1; queue[0]=i;
    for (let k=0; k<n; k++) for (const step of d) {
      const p=queue[k]+step;
      if (!valid[p]) closed=false;
      else if (!bits[p] && !labels[p]) {
        labels[p]=-1;
        queue[n++]=p;
      }
    }
    if (!closed || n<48) continue;
    cells.push(n);
    for (let k=0; k<n; k++) labels[queue[k]]=cells.length;
  }
  const borders=new Map(), around=offsets(w);
  for (const i of pixels) {
    const ids=new Set(around.map(s=>labels[i+s]).filter(id=>id>0));
    if (ids.size!==2) continue;
    const [a,b]=ids;
    const key=Math.min(a,b)+"/"+Math.max(a,b);
    borders.set(key,(borders.get(key)||0)+1);
  }
  return {cells,pairs:[...borders.values()].filter(n=>n>=6).length};
}

export function network(a, w, h) {
  if (!Number.isInteger(w) || !Number.isInteger(h) || w<=0 || h<=0 || a.length!==w*h)
    throw Error("Invalid raster dimensions");
  const valid=support(a,w,h,5);
  const {bright,dark,threshold,total}=contrast(a,w,valid);
  function trace(values) {
    const bits=new Uint8Array(a.length), d=offsets(w);
    // Hysteresis keeps faint continuations, never growing through missing pixels.
    const queue=[];
    for (let i=0; i<values.length; i++) if (values[i]>=threshold) {
      bits[i]=1;
      queue.push(i);
    }
    for (const i of queue) for (const s of d) {
      if (!bits[i+s] && values[i+s]>=threshold*.58) {
        bits[i+s]=1;
        queue.push(i+s);
      }
    }
    // A one-pixel dip is bridged only across aligned support on both sides.
    const filled=bits.slice();
    for (let i=0; i<bits.length; i++) if (valid[i] && !bits[i]) {
      for (let j=0; j<4; j++) {
        const s=d[j];
        if (bits[i-s] && bits[i+s] && bits[i-2*s] && bits[i+2*s]) {
          filled[i]=1;
          break;
        }
      }
    }
    thin(filled,w);
    const g=graph(filled,w);
    return {...g,...faces(filled,w,valid,g.pixels)};
  }
  return {w,h,total,threshold,bright:trace(bright),dark:trace(dark)};
}
