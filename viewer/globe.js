'use strict';
const $=id=>document.getElementById(id);
const {sites,assets}=data;
const stage=$('orbit'), canvas=$('map'), marks=$('marks');
const PI=Math.PI, D=PI/180, R=6051;
const wrap=a=>((a+180)%360+360)%360-180;
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const fmt=x=>x.toFixed(2).replace('.',',');
const position=(a,b)=>fmt(Math.abs(a))+'° '+(a<0?'S':'N')+'   ·   '+fmt((b%360+360)%360)+'° E';
let opposite=false,activeField=null,showLines=true,traceMode=false;
let W,H,r0,lat=29,lon=10,zoom=1,selected=0,mode='copper',grid=false,ready=false;
let ground,valid,hmap,tiles=[],frame,timer,drag,pins=[];
const px=(base,i)=>base[i*4];
// RFC 1924, with three HTML-safe substitutions as in tools/pack.py.
const digits=new Uint8Array(128);
Array.from('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%:()*+-;.=,?@^_`{|}~',
  (ch,i)=>digits[ch.charCodeAt(0)]=i);
async function decode([type,length,src]){
  const raw=new Uint8Array(length);
  for(let i=0,j=0;i<src.length;i+=5){
    let word=0;
    for(let k=0;k<5;k++)word=85*word+digits[src.charCodeAt(i+k)];
    for(let n=24;n>=0&&j<length;n-=8)raw[j++]=word>>>n;
  }
  const img=new Image();
  img.src=URL.createObjectURL(new Blob([raw],{type:'image/'+type}));
  try{await img.decode()}finally{URL.revokeObjectURL(img.src)}
  const c=document.createElement('canvas');
  c.width=img.width;c.height=img.height;
  const g=c.getContext('2d',{willReadFrequently:true});
  g.drawImage(img,0,0);
  const a=g.getImageData(0,0,c.width,c.height).data;
  c.width=c.height=1;
  return a;
}
function project(a,b){
  const t=(b-lon)*D,k=Math.cos(a*D),y=Math.sin(a*D),f=k*Math.cos(t);
  const c=Math.cos(lat*D),s=Math.sin(lat*D),r=r0*zoom;
  return [W/2+r*k*Math.sin(t),H/2-r*(y*c-f*s),y*s+f*c];
}
function unproject(x,y){
  const r=r0*zoom,u=(x-W/2)/r,v=(H/2-y)/r,w=1-u*u-v*v;
  if(w<0)return null;
  const c=Math.cos(lat*D),s=Math.sin(lat*D),f=Math.sqrt(w);
  return [Math.asin(clamp(v*c+f*s,-1,1))/D,wrap(lon+Math.atan2(u,f*c-v*s)/D)];
}
function inside(t,a,b){
  return a<=t.north&&a>t.south&&b>=t.west&&b<t.east;
}
function pixel(t,a,b){
  const w=t.window[2],h=t.window[3];
  const i=Math.floor((b-t.west)/(t.east-t.west)*w);
  const j=Math.floor((t.north-a)/(t.north-t.south)*h);
  return (j*w+i)*4;
}
function elevation(a,b){
  let j=clamp(Math.floor((90-a)*1024/180),0,1023);
  let i=Math.floor((b+180)*2048/360)%2048;
  const k=4*(2048*j+i);
  return hmap[k+2]===0?null:hmap[k]*256+hmap[k+1]-4000;
}
function colors(anchors){
  return Array.from({length:256},(_,i)=>{
    const step=i/255*(anchors.length-1),k=Math.min(anchors.length-2,Math.floor(step));
    return anchors[k].map((x,j)=>x+(anchors[k+1][j]-x)*(step-k));
  });
}
const copper=colors([[16,10,9],[64,29,15],[144,72,37],[227,147,87],[255,231,191]]);
const mono=colors([[0,0,0],[255,255,255]]);
const levels=colors([[38,69,104],[73,140,146],[216,187,126],[229,141,84],[255,246,231]]);
function paint(fast=false){
  if(!ready)return;
  const ctx=canvas.getContext('2d');
  const scale=fast?Math.min(1,450/Math.max(W,H)):Math.min(devicePixelRatio,1.65,1650/Math.max(W,H));
  const w=canvas.width=Math.round(W*scale),h=canvas.height=Math.round(H*scale);
  const image=ctx.createImageData(w,h),p=image.data;
  const r=r0*zoom*scale,cl=Math.cos(lat*D),sl=Math.sin(lat*D);
  const palette=mode==='copper'?copper:mono;
  const tint=mode==='copper',topo=mode==='height';
  const maxwellTile=mode==='radar'&&!opposite&&sites[selected].id==='PIA00149'?tiles[selected]:null;
  const near=tiles.filter(t=>zoom>6&&Math.abs(lat-(t.north+t.south)/2)<0.6+H/(zoom*r0*D));
  for(let y=0;y<h;y++){
    const v=(h/2-y-.5)/r;
    if(Math.abs(v)>1) continue;
    const edge=r*Math.sqrt(1-v*v);
    for(let x=Math.max(0,Math.floor(w/2-edge));x<Math.min(w,w/2+edge);x++){
      const u=(x+.5-w/2)/r,z2=1-u*u-v*v;
      if(z2<0)continue;
      const z=Math.sqrt(z2);
      const a=Math.asin(clamp(v*cl+z*sl,-1,1))/D;
      let b=lon+Math.atan2(u,z*cl-v*sl)/D;
      if(b>=180)b-=360;else if(b< -180)b+=360;
      let color=null,isTile=false;
      if(topo){
        const m=elevation(a,b);
        if(m!==null)color=levels[clamp(Math.round((m+3000)*255/15000),0,255)];
      }else{
        for(let i=0;i<near.length;i++){
          const t=near[i];
          if(inside(t,a,b)){
            const dn=(opposite&&t.other&&t===tiles[selected]?t.other:t.data)[pixel(t,a,b)];
            if(dn){
              // Match the contrast of the five-region overview in the sidebar.
              const level=t===maxwellTile?(dn-108)*255/113:(dn-125)*1.8+138;
              color=palette[clamp(Math.round(level),t===maxwellTile?0:12,255)];isTile=true;
            }
            break;
          }
        }
        if(!color){
          const j=Math.min(2047,Math.floor((90-a)*2048/180));
          const i=Math.min(4095,Math.floor((b+180)*4096/360));
          const k=(j*4096+i)*4;
          if(valid[k])color=palette[ground[k]];
        }
      }
      const k=(y*w+x)*4;
      if(!color){p[k]=18;p[k+1]=34;p[k+2]=52;p[k+3]=255;continue}
      const light=tint&&zoom<4?(.21+1.01*Math.pow(Math.max(0,.82*z-.52*u+.28*v),.64)):1;
      const edgeGlow=tint&&zoom<3?Math.pow(1-z,5)*68:0;
      const power=light*(!topo && !isTile && near.length && zoom>38 ? .32 : 1);
      p[k]=color[0]*power+edgeGlow;p[k+1]=color[1]*power+edgeGlow*.68;
      p[k+2]=color[2]*power+edgeGlow*.41;p[k+3]=255;
    }
  }
  ctx.putImageData(image,0,0);
  annotate();
}
// Map the measured image fractions back through the same projection as the FMAP
// pixels. Mark only the source view. A change of radar look can move features.
function endpoints(tile,segment){
  return [1,2].map(n=>[
    tile.north+(tile.south-tile.north)*segment['y'+n],
    tile.west+(tile.east-tile.west)*segment['x'+n]
  ]);
}
function drawSegments(c){
  const site=sites[selected],t=site.tile;
  const local=mode!=='height'&&!opposite&&zoom>24;
  const compare=local&&site.trace&&traceMode;
  $('beta').hidden=!(local&&site.trace);
  $('betamode').setAttribute('aria-pressed',String(!!compare));
  $('betanote').hidden=!compare;
  const visible=local&&!compare&&site.lines.length>0;
  $('lines').hidden=!visible;
  $('segments').hidden=!visible||!showLines;
  if(compare){
    c.save();
    for(const key of ['projection','observed']){
      const forecast=key==='projection';
      c.setLineDash(forecast?[6,5]:[]);
      for(const row of sites.filter(s=>s.trace)){
        for(const seg of row.trace[key]){
          const [[x,y,z],[u,v,w]]=endpoints(row.tile,seg).map(([a,b])=>project(a,b));
          if(z<=0||w<=0)continue;
          c.beginPath();c.moveTo(x,y);c.lineTo(u,v);
          c.lineWidth=4;c.strokeStyle='#000b';c.stroke();
          c.lineWidth=2;c.strokeStyle=forecast?'#ffd18e':'#8df8ff';c.stroke();
        }
      }
    }
    c.restore();
  }
  if($('segments').hidden)return;
  const active=$('segment').selectedIndex;
  c.save();
  c.lineCap='round';
  c.font='bold 11px system-ui';c.textAlign='center';c.textBaseline='middle';
  // The chosen line stays visible even when two proposals cross.
  const order=site.lines.map((s,i)=>i).filter(i=>i!==active);
  order.push(active);
  for(const i of order){
    const points=endpoints(t,site.lines[i]).map(([a,b])=>project(a,b));
    if(points.some(p=>p[2]<=0))continue;
    const [[x,y],[u,v]]=points;
    if(Math.hypot(u-x,v-y)<4)continue;
    const focus=i===active,ink=focus?'#8df8ff':'#fff';
    c.beginPath();c.moveTo(x,y);c.lineTo(u,v);
    c.strokeStyle='#000b';c.lineWidth=focus?4:3;c.stroke();
    c.strokeStyle=ink;c.lineWidth=focus?2:1.2;c.stroke();
    if(focus){
      const size=Math.hypot(u-x,v-y);
      const tx=x+11*(x-u)/size,ty=y+11*(y-v)/size;
      c.beginPath();c.arc(tx,ty,9,0,2*PI);
      c.fillStyle='#061820';c.fill();c.strokeStyle=ink;c.lineWidth=1;c.stroke();
      c.fillStyle=ink;c.fillText(String(i+1),tx,ty);
    }
  }
  c.restore();
}
// The same five FMAP rectangles as in the Explorer, projected onto the globe.
const maxwellLang=new URLSearchParams(location.search).get('lang')==='en'?'en':'de';
$('mx-atlas').lang=maxwellLang;
if(maxwellLang==='en')$('maxwell-overview').textContent='All five';
const maxwell=maxwellStudy($('mx-atlas'),maxwellLang,focusMaxwell,()=>schedule());
let maxwellTargets=[];
function maxwellPoint(x,y){
  const t=sites[selected].tile;
  return [t.north+(t.south-t.north)*y/768,t.west+(t.east-t.west)*x/1536];
}
$('maxwell-overview').onclick=()=>focusMaxwell(maxwell.extent);
function focusMaxwell([x,y,w,h]){
  opposite=false;$('other').setAttribute('aria-pressed','false');
  activeField=null;$('field').value='';$('info').textContent='';
  [lat,lon]=maxwellPoint(x+w/2,y+h/2);
  zoom=Math.min(W*.78/w,H*.61/h)*R/(.075*r0);
  setMode('radar');
}
function drawMaxwell(c){
  maxwellTargets=[];
  const local=sites[selected].id==='PIA00149'&&mode!=='height'&&!opposite&&zoom>=30;
  $('maxwell-overview').hidden=!local;
  if(!local)return;
  c.save();
  c.font='600 12px system-ui';c.textAlign='center';c.textBaseline='middle';
  maxwell.boxes.forEach(([x,y,w,h],i)=>{
    const points=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
      .map(([u,v])=>project(...maxwellPoint(u,v)));
    if(points.some(p=>p[2]<=0))return;
    const [[a,b],[d],[,e]]=points;
    if(d-a<6||d<0||a>W||e<0||b>H)return;
    const ink=i===maxwell.active?'#ffd39e':'#93e5e3';
    c.beginPath();
    for(const [u,v] of points)c.lineTo(u,v);
    c.closePath();
    c.strokeStyle='#030d19c4';c.lineWidth=3.5;c.stroke();
    c.strokeStyle=ink;c.lineWidth=1.5;c.stroke();
    const label=zoom>=190&&i<3?(i+1)+' · '+maxwell.labels[i]:String(i+1);
    const width=Math.ceil(c.measureText(label).width)+10;
    const left=Math.max(0,a-width), top=left+width>a+1?(i===1?e:b-18):b;
    c.fillStyle=ink;c.fillRect(left,top,width,18);
    c.fillStyle='#061820';c.fillText(label,left+width/2,top+9);
    maxwellTargets.push({i,left:a,right:d,top:b,bottom:e},{i,left,right:left+width,top,bottom:top+18});
  });
  c.restore();
}
function annotate(){
  const c=marks.getContext('2d'),d=marks.width/W;
  c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,W,H);
  c.lineWidth=.85;c.font='12px system-ui';
  function line(points,color){
    c.strokeStyle=color;c.beginPath();let last=false;
    for(const [a,b] of points){
      let [x,y,z]=project(a,b);
      if(z<=0){last=false;continue}
      if(last)c.lineTo(x,y);else c.moveTo(x,y);
      last=true;
    }
    c.stroke();
  }
  if(grid){
    let step=zoom<3?15:zoom<15?5:zoom<65?1:.1;
    const margin=Math.min(180,120/zoom),a0=Math.max(-90,Math.floor((lat-margin)/step)*step);
    const a1=Math.min(90,lat+margin),span=Math.min(180,margin/Math.max(.001,Math.cos((Math.abs(lat)+margin)*D)));
    const b0=Math.floor((lon-span)/step)*step,b1=lon+span;
    const pts=(x,y)=>Array.from({length:181},(_,i)=>x+(y-x)*i/180);
    let col='rgba(242,243,243,.34)';
    for(let a=a0;a<a1;a+=step)line(pts(b0,b1).map(b=>[a,b]),col);
    for(let b=b0;b<b1;b+=step*Math.max(1,Math.ceil(span/(step*80))))line(pts(a0,a1).map(a=>[a,b]),col);
  }
  if(activeField&&zoom>20){
    const t=sites[selected].tile, a=activeField.lat, b=wrap(activeField.lon_e);
    const dx=(t.east-t.west)/8,dy=(t.north-t.south)/4;
    line([[a+dy,b-dx],[a+dy,b+dx],[a-dy,b+dx],[a-dy,b-dx],[a+dy,b-dx]],'#ffcf91');
  }
  pins=[];
  for(const [i,s] of sites.entries()){
    const [x,y,z]=project(s.lat,s.lon);
    if(z<=.025)continue;
    if(zoom>10&&mode!=='height'){
      const {north:a,west:b,south:f,east:e}=s.tile;
      line([[a,b],[a,e],[f,e],[f,b],[a,b]],'#ffd4a7');
    }
    if(zoom>24||x<0||y<0||x>W||y>H)continue;
    // Keep the true location at the end of a short leader when dots overlap.
    let px=x,py=y;
    for(let trial=0;trial<16&&pins.some(p=>Math.hypot(p.x-px,p.y-py)<24);trial++){
      const a=trial*PI/4+PI/2,r=25+Math.floor(trial/8)*16;
      px=clamp(x+r*Math.cos(a),8,W-8);py=clamp(y+r*Math.sin(a),8,H-8);
    }
    const fill=data.scale[s.grade].hex;
    if(px!==x||py!==y){
      c.strokeStyle=fill;c.lineWidth=1;c.beginPath();c.moveTo(x,y);c.lineTo(px,py);c.stroke();
    }
    pins.push({x:px,y:py,i,fill});
  }
  for(const {x,y,i,fill} of pins){
    const active=i===selected, radius=[8,7,6,5.5,5,4.5][sites[i].grade];
    c.beginPath();c.arc(x,y,radius,0,2*PI);
    c.fillStyle=fill;c.strokeStyle='#0a0c11';c.lineWidth=2;c.fill();c.stroke();
    if(active){
      c.strokeStyle=fill;c.beginPath();c.arc(x,y,radius+4,0,2*PI);c.stroke();
    }
  }
  const picked=pins.find(p=>p.i===selected);
  if(picked){
    const {x,y,fill}=picked,name=sites[selected].name,width=c.measureText(name).width+14;
    const left=clamp(x+15+width<W?x+15:x-width-15,0,W-width);
    const top=clamp(y-12,0,H-24);
    if(!pins.some(p=>p.i!==selected&&p.x>=left-7&&p.x<=left+width+7&&Math.abs(p.y-top-12)<19)){
      c.fillStyle='#070a0ce3';c.fillRect(left,top,width,24);
      c.fillStyle=fill;c.fillText(name,left+7,top+16);
    }
  }
  drawSegments(c);
  drawMaxwell(c);
  c.strokeStyle='#fff';c.lineWidth=1;c.shadowColor='black';c.shadowBlur=3;
  c.beginPath();
  for(let i of [-1,1]){
    c.moveTo(W/2+4*i,H/2);c.lineTo(W/2+12*i,H/2);
    c.moveTo(W/2,H/2+4*i);c.lineTo(W/2,H/2+12*i);
  }
  c.stroke();c.shadowBlur=0;
  $('read').textContent=position(lat,lon);
  const tile=zoom>6&&tiles.find(t=>inside(t,lat,lon));
  const h=elevation(lat,lon);
  let current=mode==='height'?(h===null?'Keine Höhendaten':'GTDR · ca. '+Math.round(h/100)*100+' m'):
    'Magellan · C3 Übersicht';
  if(mode!=='height'){
    const k=4*(Math.min(2047,Math.floor((90-lat)*2048/180))*4096+Math.floor((lon+180)*4096/360)%4096);
    if(!valid[k])current='C3 · Datenlücke';
    if(tile){
      const flip=opposite&&tile===tiles[selected]&&tile.other;
      current=(flip?tile.other:tile.data)[pixel(tile,lat,lon)]?'FMAP · '+(flip?'Gegenblick':sites[tiles.indexOf(tile)].name)+' · 75 m Raster':'FMAP · Datenlücke';
    }
  }
  $('source').textContent=current;
  const unit=[.1,.2,.5,1,2,5,10,20,50,100,200,500,1000,2000,5000].filter(l=>l*r0*zoom/R<130).pop()||.1;
  $('rule').style.width=(2*r0*zoom*Math.sin(unit/(2*R)))+'px';
  $('distance').textContent=unit.toLocaleString('de-DE')+' km · Bildmitte';
}
function schedule(fast=false){
  cancelAnimationFrame(frame);clearTimeout(timer);
  frame=requestAnimationFrame(()=>paint(fast));
  if(fast)timer=setTimeout(()=>schedule(false),150);
}
// FMAP uses an equatorial grid. True east-west distances shrink with latitude.
function extent({lat,tile:t}){
  return [(t.east-t.west)*Math.cos(lat*D)*D*R,(t.north-t.south)*D*R];
}
function fitTile(){
  const [width,height]=extent(sites[selected]);
  return Math.min(W*.91/width,H*.71/height)*R/r0;
}
function size(){
  const fitted=r0 && zoom===fitTile();
  W=stage.clientWidth;H=stage.clientHeight;r0=Math.min(W*.445,H*.398);
  if(fitted)zoom=fitTile();
  marks.width=W*Math.min(2,devicePixelRatio);marks.height=H*Math.min(2,devicePixelRatio);
  const sky=$('sky');sky.width=W;sky.height=H;
  let seed=93;const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
  const g=sky.getContext('2d');
  for(let i=0;i<W*H/2300;i++){g.fillStyle='rgba(245,231,210,'+(.065+rnd()*.41)+')';g.fillRect(rnd()*W,rnd()*H,1.1,1.1)}
  schedule();
}
function setMode(m){
  mode=m;for(const id of ['copper','radar','height'])$(id).setAttribute('aria-pressed',String(m===id));
  $('legend').hidden=m!=='height';schedule();
}
function select(i,center=true){
  selected=i;const s=sites[i];activeField=null;opposite=false;
  $('mx-atlas').hidden=s.id!=='PIA00149';
  maxwellTargets=[];
  traceMode=false;
  if(s.trace){
    const {bright,n}=s.trace.fixed;
    $('betacount').textContent=bright+' von '+n+' Abschnitten auf der vorhergesagten Linie sind hell.';
  }
  $('segment').replaceChildren(...s.lines.map((l,n)=>new Option(
    'Linie '+(n+1)+' · '+fmt(l.km)+' km · '+fmt(l.deg)+'°',n)));
  $('other').hidden=!s.other;$('other').setAttribute('aria-pressed','false');
  $('study').hidden=!s.fields.length;
  $('info').textContent='';
  $('field').replaceChildren(new Option('Feld und Prüfabstand …',''));
  for(const f of [...s.fields].sort((a,b)=>a.id.localeCompare(b.id))){
    $('field').add(new Option(f.id.slice(-2)+'   ·   '+(f.primary?fmt(f.primary.km)+' km   /   '+f.primary.angle+'°':'ohne Wert'),f.id));
  }$('place').value=i;
  const grade=data.scale[s.grade];
  $('grade').textContent=grade.de+' · '+grade.title_de;
  $('reason').textContent=s.why;
  for(const id of ['grade','place'])$(id).style.setProperty('--tone',grade.hex);
  $('counter').textContent=[s.rank+1,sites.length].map(n=>String(n).padStart(2,'0')).join(' / ');
  $('meta').textContent='FMAP · ca. '+extent(s).map(Math.round).join(' × ')+' km pro Ausschnitt';
  for(const item of ['name','kind'])$(item).textContent=s[item];
  $('loc').textContent=s.anchor+' · '+position(s.lat,s.lon);
  $('ht').textContent='GTDR am Punkt · '+(s.gtdr_m===null?'keine Daten':(s.gtdr_m>0?'+':'')+s.gtdr_m.toLocaleString('de-DE')+' m');
  const scene=s.context?sites.find(item=>item.id===s.context):s;
  $('photo').src=$('big').src=scene.image;
  $('photo').alt=$('big').alt=scene.kind+' · '+scene.name;
  $('caption').textContent=scene.name+' · NASA/JPL · '+scene.id;
  $('photoid').textContent=scene.id+'  ↗';$('desc').textContent=s.note;
  $('origin').href=s.source;$('full').href=$('original').href=s.url;
  if(center){lat=s.lat;lon=wrap(s.lon);zoom=1.05}
  schedule();
}
function change(f){zoom=clamp(zoom*f,1,sites[selected].id==='PIA00149'?5000:1000);schedule(true)}
function home(){activeField=null;$('field').value='';$('info').textContent='';lat=29;lon=10;zoom=1;schedule()}
function locate(){
  activeField=null;$('field').value='';$('info').textContent='';
  const s=sites[selected];lat=s.lat;lon=wrap(s.lon);
  zoom=fitTile();
  setMode('radar');
}
$('other').onclick=()=>{
  opposite=!opposite;$('other').setAttribute('aria-pressed',String(opposite));
  if(!activeField || zoom<10)locate();else setMode('radar');
};
$('field').onchange=()=>{
  const field=sites[selected].fields.find(v=>v.id===$('field').value);
  if(!field)return locate();
  activeField=field;
  lat=field.lat;lon=wrap(field.lon_e);
  zoom=Math.min(W*.78,H*.65)*R/(28.8*r0);
  const p=field.primary;
  const st=field.stability;
  $('info').textContent=p?('Abstand im ersten Blick entlang '+p.angle+'° ab Nord. '+
    (field.opposite_fixed?(field.opposite_fixed.passes?'Gegenblick erfüllt die Vorzeichenregel.':'Gegenblick erfüllt die Kriterien nicht.'):'Kein auswertbarer Gegenblick.')+
    (field.axis_warning?' Nahe der Bildachse.':'')+(field.boundary?' Am Suchrand.':'')+
    (st?' Stabil in '+st.left.subfields+'/9 Teilfenstern'+(st.right?', im Gegenblick '+st.right.subfields+'/9.':'.'):'')+
    (field.secondary?' Zweite Richtung '+field.secondary.angle+'° bei '+fmt(field.secondary.km)+' km.':'')):'Kein Wert.';
  setMode('radar');
};
function pointer(e){
  const rect=canvas.getBoundingClientRect();return [e.clientX-rect.left,e.clientY-rect.top];
}
canvas.onpointerdown=e=>{
  canvas.setPointerCapture(e.pointerId);
  const [x,y]=pointer(e);drag={x,y,lat,lon,id:e.pointerId};
};
canvas.onpointermove=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const [x,y]=pointer(e),r=r0*zoom;
  lon=wrap(drag.lon-(x-drag.x)/(r*D*Math.max(.09,Math.cos(drag.lat*D))));
  lat=clamp(drag.lat+(y-drag.y)/(r*D),-90,90);
  schedule(true);
};
canvas.onpointerup=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const [x,y]=pointer(e);
  if(Math.hypot(x-drag.x,y-drag.y)<5){
    let pin,nearest=14;
    for(const p of pins){
      const distance=Math.hypot(p.x-x,p.y-y);
      if(distance<nearest){pin=p;nearest=distance}
    }
    const box=maxwellTargets.find(b=>x>=b.left&&x<=b.right&&y>=b.top&&y<=b.bottom);
    if(box)maxwell.choose(box.i);
    else if(pin)select(pin.i);
    else {const p=unproject(x,y);if(p)[lat,lon]=p}
  }
  drag=null;schedule();
};
canvas.onpointercancel=()=>{drag=null;schedule()};
canvas.addEventListener('wheel',e=>{e.preventDefault();change(Math.exp(-clamp(e.deltaY,-150,150)*.0027))},{passive:false});
canvas.onkeydown=e=>{
  const k=e.key;if(!['+','-','=','Home','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(k))return;
  e.preventDefault();if(k==='Home')return home();
  if(k==='-'||k==='+'||k==='=')return change(k==='-'?.65:1.55);
  const step=8/zoom;
  lat=clamp(lat+(k==='ArrowUp'?step:k==='ArrowDown'?-step:0),-90,90);
  lon=wrap(lon+(k==='ArrowRight'?step:k==='ArrowLeft'?-step:0));schedule();
};
for(const m of ['copper','radar','height'])$(m).onclick=()=>setMode(m);
$('home').onclick=home;$('plus').onclick=()=>change(1.7);$('minus').onclick=()=>change(1/1.7);
$('grid').onclick=()=>{$('grid').setAttribute('aria-pressed',String(grid=!grid));schedule()};
$('thumb').onclick=()=>$('detail').showModal();$('close').onclick=()=>$('detail').close();
$('zoomtile').onclick=locate;
$('betamode').onclick=()=>{traceMode=!traceMode;schedule()};
$('betafit').onclick=()=>{
  const tiles=sites.filter(s=>s.trace).map(s=>s.tile);
  const strip={north:Math.max(...tiles.map(t=>t.north)),south:Math.min(...tiles.map(t=>t.south)),
               west:Math.min(...tiles.map(t=>t.west)),east:Math.max(...tiles.map(t=>t.east))};
  lat=(strip.north+strip.south)/2;lon=(strip.west+strip.east)/2;
  const [w,h]=extent({lat,tile:strip});
  zoom=Math.min(W*.9/w,H*.74/h)*R/r0;
  traceMode=true;setMode('radar');
};
$('lines').onclick=()=>{
  showLines=!showLines;
  $('lines').setAttribute('aria-pressed',String(showLines));schedule();
};
$('focusline').onclick=$('segment').onchange=()=>{
  const s=sites[selected],segment=s.lines[$('segment').selectedIndex];
  const [a,b]=endpoints(s.tile,segment);
  lat=(a[0]+b[0])/2;lon=wrap((a[1]+b[1])/2);
  zoom=clamp(Math.min(W,H)*.55*R/(r0*segment.km),fitTile(),1000);
  activeField=null;$('field').value='';$('info').textContent='';
  schedule();
};
data.scale.forEach(({de,hex,title_de},grade)=>{
  const items=sites.filter(s=>s.grade===grade).sort((a,b)=>a.rank-b.rank);
  const mark=document.createElement('span');
  mark.style.setProperty('--tone',hex);
  mark.title=title_de;
  mark.textContent=de+' '+items.length;
  $('scale').append(mark);
  if(!items.length)return;
  const group=document.createElement('optgroup');
  group.label=de+' · '+title_de;
  for(const s of items)group.append(new Option(s.name,sites.indexOf(s)));
  $('place').append(group);
});
$('place').onchange=e=>select(+e.target.value);
window.addEventListener('resize',size);
function openLocation(){
  const key=location.hash.slice(1);
  const i=sites.findIndex(s=>s.id===(key==='PIA00149-A3'?'PIA00149':key));
  if(i<0){select(0,false);home();return}
  select(i,false);
  if(sites[i].id==='PIA00149')focusMaxwell(maxwell.extent);
  else locate();
}
window.addEventListener('hashchange',openLocation);
size();openLocation();
async function boot(){
  [ground,valid,hmap]=await Promise.all(['surface.jpg','surface-valid.png','gtdr.png'].map(f=>decode(assets[f])));
  tiles=await Promise.all(sites.map(async s=>({...s.tile,data:await decode(s.pixels),other:s.other?await decode(s.other):null})));
  maxwell.load(tiles[sites.findIndex(s=>s.id==='PIA00149')].data);
  ready=true;$('loading').hidden=true;paint();
}
boot().catch(err=>{$('loading').textContent='Karte konnte nicht geladen werden.';console.error(err)});
