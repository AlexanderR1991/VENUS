/* Magellan GTDR values in metres above the 6051 km reference sphere, 2048 × 1024. */
function buildWaterModel(z) {
  "use strict";
  const W=2048,H=1024, R=6051, rad=Math.PI/180, empty=-32768;
  if (z.length!==W*H) throw Error("Unexpected topography grid");
  const area=new Float64Array(20000), vol=new Float64Array(20000);
  const phi=y=>90-(y+.5)*180/H, lambda=x=>((x+.5)*360/W+180)%360;
  const km=R*Math.PI/H;
  let cells=0, measured=0, total=0;
  for(let y=0;y<H;y++){
    const weight=Math.cos(phi(y)*rad);
    total+=W*weight;
    for(let i=y*W;i<(y+1)*W;i++){
      const level=z[i];
      if(level===empty)continue;
      if(level < -4000 || level>15999) throw Error("Elevation outside range");
      area[level+4000]+=weight;
      cells++;measured+=weight;
    }
  }
  if(!cells)throw Error("Empty grid");
  for(let i=1;i<area.length;i++){
    vol[i]=vol[i-1]+area[i-1]/measured;
    area[i]+=area[i-1];
  }
  function flood(gel){
    if(!Number.isFinite(gel)||gel<0||gel>1000)throw RangeError("Water depth");
    if(gel===0)return {gel,level:null,wet:0};
    let i=1;
    while(i<vol.length&&vol[i]<gel)i++;
    const level=i-4000-(vol[i]-gel)*measured/area[i-1];
    return {gel,level,wet:area[i-1]/measured};
  }
  function distance(a,b){
    const t=Math.sin((a.lat-b.lat)*rad/2)**2+
      Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin((a.lon-b.lon)*rad/2)**2;
    return 2*R*Math.asin(Math.sqrt(Math.min(1,t)));
  }
  function select(level){
    if(level===null)return {sites:[],candidates:0};
    const list=[];
    for(let y=6;y<H-6;y++){
      const lat=phi(y),dxkm=km*Math.cos(lat*rad);
      if(Math.abs(lat)>60)continue;
      const group=[];
      for(let j=-4;j<=4;j++)for(let i=-9;i<=9;i++){
        const d=Math.hypot(j*km,i*dxkm);
        if(d<=75)group.push([i,j,d]);
      }
      for(let x=0;x<W;x++){
        const alt=z[y*W+x],h=alt-level;
        if(h<50||h>250)continue;
        let dry=0,s=0,sq=0,near=Infinity,gap=false;
        for(const [i,j,d] of group){
          const v=z[(y+j)*W+((x+i+W)%W)];
          if(v===empty){gap=true;break}
          if(v<level){near=Math.min(near,d);continue}
          dry++;s+=v;sq+=v*v;
        }
        const share=dry/group.length;
        if(gap||near>30||share<.55||share>.8)continue;
        list.push({x,y,lat,lon:lambda(x),alt,near,share,sd:Math.sqrt(Math.max(0,sq/dry-(s/dry)**2))});
      }
    }
    list.sort((a,b)=>a.sd-b.sd||a.y-b.y||a.x-b.x);
    const sites=[];
    for(const a of list){
      if(sites.every(b=>distance(a,b)>=3000)) sites.push(a);
      if(sites.length===3)break;
    }
    return {sites,candidates:list.length};
  }
  return {cells,coverage:measured/total,flood,select};
}
