'use strict';
const $=id=>document.getElementById(id);
const {sites,assets}=data;
const stage=$('orbit'), canvas=$('map'), marks=$('marks');
const PI=Math.PI, D=PI/180, R=6051;
const wrap=a=>((a+180)%360+360)%360-180;
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const fmt=x=>x.toFixed(2).replace('.',',');
const position=(a,b)=>fmt(Math.abs(a))+'° '+(a<0?'S':'N')+'   ·   '+fmt((b%360+360)%360)+'° E';
let opposite=false,activeField=null;
let W,H,r0,lat=29,lon=10,zoom=1,selected=0,mode='copper',grid=false,ready=false;
let ground,valid,hmap,tiles=[],frame,timer,drag,pins=[];
const px=(base,i)=>base[i*4];
async function decode(src){
  const img=new Image();
  img.src=src; await img.decode();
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
            if(dn){color=palette[clamp(Math.round((dn-125)*1.8+138),12,255)];isTile=true}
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
    pins.push({x,y,i});
    const active=i===selected,fill=active?'#ffc089':'#fff';
    c.beginPath();c.arc(x,y,active?6:4,0,2*PI);
    c.fillStyle=fill;c.strokeStyle='#151515';c.lineWidth=1.5;c.fill();c.stroke();
    if(active){
      c.strokeStyle=fill;c.beginPath();c.arc(x,y,10,0,2*PI);c.stroke();
      const width=c.measureText(s.name).width+14;
      const left=x+15+width<W?x+15:x-width-15;
      c.fillStyle='#070a0ce3';c.fillRect(left,y-12,width,24);
      c.fillStyle=fill;c.fillText(s.name,left+7,y+4);
    }
  }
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
function size(){
  W=stage.clientWidth;H=stage.clientHeight;r0=Math.min(W*.445,H*.398);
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
  $('other').hidden=!s.other;$('other').setAttribute('aria-pressed','false');
  $('info').textContent='';
  $('field').replaceChildren(new Option('Feld und Prüfabstand …',''));
  for(const f of [...s.fields].sort((a,b)=>a.id.localeCompare(b.id))){
    $('field').add(new Option(f.id.slice(-2)+'   ·   '+(f.primary?fmt(f.primary.km)+' km   /   '+f.primary.angle+'°':'ohne Wert'),f.id));
  }$('place').value=i;
  $('counter').textContent='0'+(i+1)+' / 0'+sites.length;
  for(const item of ['name','kind'])$(item).textContent=s[item];
  $('loc').textContent=s.anchor+' · '+position(s.lat,s.lon);
  $('ht').textContent='GTDR am Punkt · '+(s.gtdr_m===null?'keine Daten':(s.gtdr_m>0?'+':'')+s.gtdr_m.toLocaleString('de-DE')+' m');
  $('photo').src=$('big').src=s.image;
  $('photo').alt=$('big').alt=s.kind+' · '+s.name;
  $('caption').textContent=s.name+' · NASA/JPL · '+s.id;
  $('photoid').textContent=s.id+'  ↗';$('desc').textContent=s.note;
  $('origin').href=s.source;$('full').href=$('original').href=s.url;
  if(center){lat=s.lat;lon=wrap(s.lon);zoom=1.05}
  schedule();
}
function change(f){zoom=clamp(zoom*f,1,1000);schedule(true)}
function home(){activeField=null;$('field').value='';$('info').textContent='';lat=29;lon=10;zoom=1;schedule()}
function locate(){
  activeField=null;$('field').value='';$('info').textContent='';
  const s=sites[selected];lat=s.lat;lon=wrap(s.lon);
  zoom=Math.min(W*.91*R/115.2,H*.71*R/57.6)/r0;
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
    const pin=pins.find(p=>Math.hypot(p.x-x,p.y-y)<14);
    if(pin)select(pin.i);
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
sites.forEach((s,i)=>$('place').add(new Option(s.name,i)));
$('place').onchange=e=>select(+e.target.value);
window.addEventListener('resize',size);
size();select(0,false);
async function boot(){
  [ground,valid,hmap]=await Promise.all(['surface.jpg','surface-valid.png','gtdr.png'].map(f=>decode(assets[f])));
  tiles=await Promise.all(sites.map(async s=>({...s.tile,data:await decode(s.pixels),other:s.other?await decode(s.other):null})));
  ready=true;$('loading').hidden=true;paint();
}
boot().catch(err=>{$('loading').textContent='Karte konnte nicht geladen werden.';console.error(err)});
