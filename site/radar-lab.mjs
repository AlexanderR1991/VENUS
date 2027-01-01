import {clamp, fetchOK, radar, topography} from './terrain-model.mjs';
import {mesh, paint, profile} from './terrain-view.mjs?v=cuts1';
import {ovda, preset} from './terrain-section.mjs';
import {renderCut} from './section-view.mjs';

const $=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const jumpToCut=location.hash==='#section';
const en=query.get('lang')==='en', lang=en?'en':'de';
const t=(a,b)=>en?b:a;
const fmt=(n,d=0)=>n.toLocaleString(lang,{minimumFractionDigits:d,maximumFractionDigits:d});
const metres=n=>Number.isFinite(n)?fmt(n)+' m':t('Messlücke','Data gap');
const side=row=>row.side==='Left'?t('Linksblick','Left look'):t('Rechtsblick','Right look');
const name=row=>row.name?.[lang] || row.window;
const view=$('surface'), chart=$('chart');
const gal=en?'images.html':'aufnahmen.html';
if(en){
  document.documentElement.lang='en';
  document.title='VENUS · 3D radar lab';
  document.querySelectorAll('[data-en]').forEach(n=>n.textContent=n.dataset.en);
  $('language').textContent='DE';$('home').href='en.html#radar';
}
view.setAttribute('aria-label',t('Geländemodell. Mit Pfeiltasten drehen und kippen.','Terrain model. Use arrow keys to rotate and tilt.'));
chart.setAttribute('aria-label',t('Höhenprofil von West nach Ost in Kilometern','West to east elevation profile, distance in km'));
const defaults=()=>({yaw:.39,tilt:.64,zoom:1,ex:6});
let data,rows,boxes,echo,current,other,request=0,pick=null,frame=0,spin=false,drag;
let quick=false;
const canvasMessage=t('Bild oder Höhendaten fehlen. Andere Aufnahme wählen.','Image or elevation unavailable. Choose a different view.');

function refreshProfile(){
  const cross=!!data.cross;
  $('whole').setAttribute('aria-pressed',String(!cross));
  $('across').setAttribute('aria-pressed',String(cross));
  $('longProfile').hidden=cross;
  $('crossProfile').hidden=!cross;
  data.transect=null;
  const span=cross?renderCut(data,current,other,boxes.get(current.window).sharedPixels>0,t,fmt,metres):profile(chart,data,fmt);
  const {model:m,cursor,cut}=data;
  $('value').textContent=metres(m.height(cursor,cut));
  $('distance').textContent=fmt(cursor*m.width,1)+t(' km von Westen · ',' km from west · ')+fmt(cut*m.depth,1)+t(' km von Norden',' km from north');
  $('spread').textContent=span?t('Profil ','Profile ')+metres(span[0])+' – '+metres(span[1]):t('Profil fehlt','Profile unavailable');
  $('cut').value=Math.round(cut*1000);$('cursor').value=Math.round(cursor*1000);
}
function draw(){
  frame=0;
  if(!data) return;
  const cam=data.camera;
  if(spin) cam.yaw+=.009;
  pick=paint(view,data,quick || spin);
  $('viewAngle').textContent=fmt(cam.tilt*180/Math.PI)+'° '+t('über Horizont','above horizon');
  if(spin) schedule();
}
function schedule(){if(!frame) frame=requestAnimationFrame(draw);}
function orbit(run){
  spin=run;
  $('spin').setAttribute('aria-pressed',String(run));
  $('spin').textContent=run?t('Anhalten','Pause'):t('Umlauf','Orbit');
  schedule();
}
function present(){
  const {model:m,mode,camera,transfer}=data;
  const joint=boxes.get(current.window).sharedPixels>0;
  const info={
    mix:t('Radarbild auf dem Höhenmodell. Die zusätzliche Schattierung folgt den Hängen.','Radar on the elevation model. Added shading follows terrain slopes.'),
    radar:t('Nur die Grauwerte der Radarvorschau auf dem Relief. Helligkeit zeigt die Stärke des Echos.','Unshaded radar preview on terrain. Brightness represents echo strength.'),
    height:t('Blau zeigt tiefere, Sand höhere Lagen innerhalb dieses Bildes. Farben und Licht sind künstlich.','Blue marks lower terrain and sand higher ground in this view. Colour and lighting are illustrative.'),
    transfer:t('Türkis zeigt ähnlichen, Orange umgekehrten Kontrast. Gedimmt fehlen Vergleichsdaten oder Kontrollen.','Teal marks similar contrast, orange reversed contrast. Dim fields lack data or controls.')
  };
  if(transfer && mode==='transfer'){
    const s=transfer.join('');
    info.transfer+=' '+t('Gleich ','Similar ')+(s.split('+').length-1)+' · '+t('Umgekehrt ','Reversed ')+(s.split('-').length-1);
  }
  $('interpretation').textContent=info[mode]+(other&&!joint?t(' Nur lokaler Gegenblick belegt.',' Only a local comparison is documented.'):'');
  const sectionState=data.cross?'&section=1'+
    ['u','v','bearing','length','shift'].map(key=>'&'+key+'='+data.cross[key]).join(''):
    current.window===ovda?'&section=0':'';
  const search='?lang='+lang+'&image='+current.id+(mode==='transfer'?'&mode=transfer':'')+sectionState;
  const anchor=data.cross?'#section':'';
  if(location.search+location.hash!==search+anchor) history.replaceState(null,'',search+anchor);
  $('language').href=search.replace('lang='+lang,'lang='+(en?'de':'en'))+anchor;
  $('heightScale').textContent=camera.ex===1?t('1× Originalmaß','1× true scale'):t('Höhen × ','Height × ')+camera.ex;
  if(data.foot)$('heightScale').textContent+=' · Ø '+data.foot+' km';
  $('ex').value=camera.ex;$('factor').textContent=camera.ex+'×';
  $('look').textContent=side(current);
  $('peer').disabled=!other;
  $('peer').textContent=other?t('Gegenblick ⇄','Opposite look ⇄'):t('Kein Gegenblick','No opposite look');
  for(const button of document.querySelectorAll('[data-mode]')){
    button.disabled=button.dataset.mode==='transfer' && !transfer;
    button.setAttribute('aria-pressed',String(mode===button.dataset.mode));
  }
  $('extent').textContent=fmt(m.width,1)+' × '+fmt(m.depth,1)+' km';
  $('range').textContent=fmt(m.min)+' – '+metres(m.max);
  $('relief').textContent=metres(m.max-m.min);
  $('step').textContent=fmt(m.stepX,2)+' × '+fmt(4.641,2)+' km';
  $('pixels').textContent=t('Abstand im korrigierten FMAP-Raster. Hier entspricht ein Pixel der Vorschau etwa ','Corrected FMAP sampling. One preview pixel here spans about ')+metres(1000*m.width/data.texture.w)+'.';
  $('gaps').textContent=m.n+' / '+m.total+t(' gültige GTDR-Rasterzentren im Ausschnitt. Fehlende Höhen lassen Löcher im Modell. Schraffuren markieren Lücken im Radarbild.',' valid GTDR grid centres in the frame. Missing elevation leaves holes in the mesh. Hatching marks gaps in the radar image.');
  refreshProfile();schedule();
}

function lesson(){
  const cues={
    'V151-240':[t('Ist das eine Canyonwand?','Is this a canyon wall?'),t('Unter den hellen Rippen tritt im Gegenblick ein dunkler Streifen hervor. Der voreingestellte Schnitt führt quer zum Band von Nordwest nach Südost. Die Höhen steigen regional an. Ob die Spur eine eigene Sohle zwischen zwei Hängen hat, bleibt offen.','A dark strip appears below the bright ribs in the opposite look. The default section crosses the band from northwest to southeast. The regional elevation rises. Whether a distinct floor lies between two slopes remains unresolved.')],
    'PIA00149':[t('Wie hoch ist das dunkle Dreieck?','How tall is the dark triangle?'),t('Verfolge das Gefälle von West nach Ost. Der Höhenmesser erfasst den Gebirgszug. Für das kleine Dreieck reicht seine Auflösung nicht. Hier fehlt auch der Gegenblick.','Follow the west to east descent. The altimeter resolves the mountain range. It cannot resolve the small triangle. An opposite look is also missing.')],
    'LADA-7':[t('Ein helles Band auf flachem Gelände','A bright ribbon on low relief'),t('Wechsle von Radar zu Höhe. Der helle Strom zieht durch einen Ausschnitt mit nur 80 m Höhenunterschied im Raster. Rauheit oder Material könnten zu seinem Kontrast beitragen. Kleine Stufen bleiben offen.','Switch from radar to elevation. The bright flow crosses a frame with just 80 m of gridded relief. Roughness or material could contribute to its contrast. Small steps remain unresolved.')],
    'V187-302':[t('Was ändert die Überhöhung?','What does exaggeration change?'),t('Schalte auf 1×. Die gemessene Höhenspanne bleibt gleich. Nur die Darstellung des Hangs ändert sich. Vergleiche den Maßstab mit LADA-7.','Select 1×. The measured span stays the same. Only the displayed slope changes. Compare this scale with LADA-7.')],
    'V187-301':[t('Ein Bild, zwei Antworten','One image, two responses'),t('Beim Öffnen liegt der Schnitt 25,2 km südlich des Nordrands. Im orange markierten Bereich bei 61,2 km fällt das Höhenprofil in eine breite Senke. Wechsle zwischen Kontrast, Gegenblick und Höhe. Das passt zu einer Flanke. Auch Lagefehler können den Kontrast umkehren.','The initial section lies 25.2 km south of the north edge. At 61.2 km the orange field lies in a broad dip in the profile. Switch between Contrast, the opposite look and Elevation. A slope could explain the reversal, as could misregistration.')],
    A09:[t('Wo wechselt die helle Seite?','Where does the bright side swap?'),t('Vergleiche das orange Feld rechts oberhalb der Mitte mit den türkisen Feldern links. Beide Reaktionen treten im selben Geflecht auf. Mit dem Gegenblick wechselst du nur die Radaraufnahme.','Compare the orange field above and right of centre with the teal ones on the left. Both responses occur in one network. Switching looks changes only the radar observation.')]
  };
  const entry=cues[current.window] || [t('Was verrät die helle Linie?','What does a bright line tell us?'),t('Suche in der Draufsicht eine Kante und setze den Schnitt darauf. Wechsle zur Höhe. Ein breiter Hang kann ein Echo erklären. Eine einzelne helle Linie genügt zur Höhenbestimmung nicht.','Find an edge from above and place the section on it. Switch to elevation. A broad slope can explain a return. A single bright line is insufficient to determine height.')];
  $('lesson').textContent=entry[0];$('guide').textContent=entry[1];
}

async function select(row,keep=false){
  if(!row)return;
  const token=++request,previous=data;
  orbit(false);drag=null;quick=false;data=null;pick=null;
  $('status').hidden=false;$('status').textContent=t('Magellan-Daten werden geladen …','Loading Magellan data …');
  $('views').value=row.id;
  view.getContext('2d').clearRect(0,0,view.width,view.height);
  $('title').textContent=name(row);
  $('position').textContent=[row.window,fmt(Math.abs(row.centre[0]),3)+(row.centre[0]<0?'° S':'° N'),fmt(row.centre[1],3)+'° E'].join('  /  ');
  $('gallery').href=gal+'?image='+row.id;
  const suffix='&image='+row.id;
  delete view.dataset.image;
  $('language').href='?lang='+(en?'de':'en')+suffix;
  history.replaceState(null,'','?lang='+lang+suffix);
  document.querySelectorAll('[data-place]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.place===row.window)));
  $('peer').disabled=true;
  document.querySelectorAll('aside, .profile, .reading, #gaps').forEach(el=>el.style.visibility='hidden');
  try{
    const box=boxes.get(row.window);
    const [texture,model]=await Promise.all([radar(row),keep&&previous?previous.model:topography(box)]);
    if(token!==request)return;
    if(!model.n)throw Error('Missing GTDR');
    current=row;
    other=rows.find(r=>r.window===row.window && r.side!==row.side);
    const check=echo[row.window];
    const transfer=box.sharedPixels>0 && other && check?.views.includes(row.id) && check.views.includes(other.id)?check.grid:null;
    const retained=keep&&previous;
    data={model,texture,geometry:retained?previous.geometry:mesh(model),transfer,
      camera:retained?previous.camera:defaults(),mode:retained?previous.mode:'mix',
      cursor:retained?previous.cursor:.5,cut:retained?previous.cut:.5,foot:+$('foot').value,section:$('line').checked};
    const first=token===1, requested=first?query.get('section'):null;
    const startCut=requested==='1' || (row.window===ovda && requested!=='0');
    if(retained) data.cross=previous.cross;
    else if(startCut){
      const c=data.cross=preset(row);
      if(first && requested==='1'){
        for(const [key,min,max] of [['u',0,1],['v',0,1],['bearing',0,180],['length',20,40],['shift',-10,10]]){
          const value=query.get(key), n=Number(value);
          if(value!==null && value.trim() && Number.isFinite(n) && n>=min && n<=max &&
             (key!=='length'||[20,40].includes(n)) && (key!=='bearing'||Number.isInteger(n)) &&
             (key!=='shift'||Number.isInteger(2*n))) c[key]=n;
        }
      }
    }
    if(!retained && row.window==='V187-302')data.camera.ex=3;
    if(token===1 && query.get('mode')==='transfer' && transfer)data.mode='transfer';
    if(!retained && row.window==='V187-301' && transfer){
      // Cross the two reversing fields. Easting 61.2 km, southing 25.2 km.
      data.cursor=8.5/16;data.cut=3.5/8;
      data.section=$('line').checked=true;
    }
    document.querySelectorAll('aside, .profile, .reading, #gaps').forEach(el=>el.style.visibility='');
    lesson();present();
    $('status').hidden=true;
    view.dataset.image=row.id;
    if(first && jumpToCut) $('section').scrollIntoView();
  }catch(error){
    if(token===request){$('status').textContent=canvasMessage;console.error(error);}
  }
}

function move(u,v){
  data.cursor=clamp(u,0,1);data.cut=clamp(v,0,1);
  data.section=$('line').checked=true;
  if(data.cross){
    Object.assign(data.cross,{u:+data.cursor.toFixed(6),v:+data.cut.toFixed(6),shift:0});
    present();
  }else{refreshProfile();schedule();}
}
function rotate(dx,dy){
  data.camera.yaw+=dx;
  data.camera.tilt=clamp(data.camera.tilt+dy,.11,Math.PI/2);
  schedule();
}
function zoom(k){if(data){data.camera.zoom=clamp(data.camera.zoom*k,.52,3.8);schedule();}}
$('plus').onclick=()=>zoom(1.2);$('minus').onclick=()=>zoom(1/1.2);
$('reset').onclick=()=>{if(data){orbit(false);data.camera=defaults();if(current.window==='V187-302')data.camera.ex=3;present();}};
$('top').onclick=()=>{if(data){orbit(false);Object.assign(data.camera,{yaw:0,tilt:Math.PI/2,zoom:1});schedule();}};
$('spin').onclick=()=>{if(data)orbit(!spin);};
$('ex').oninput=()=>{if(data){data.camera.ex=+$('ex').value;present();}};
$('true').onclick=()=>{if(data){$('ex').value=1;$('ex').oninput();}};
$('foot').onchange=()=>{if(data){data.foot=+$('foot').value;present();}};
$('line').onchange=()=>{if(data){data.section=$('line').checked;refreshProfile();schedule();}};
$('whole').onclick=()=>{if(data){data.cross=null;present();}};
function startSection(reset){
  if(!data || (!reset && data.cross))return;
  data.cross=preset(current);
  if(!reset && (data.cursor!==.5 || data.cut!==.5))Object.assign(data.cross,{u:data.cursor,v:data.cut});
  data.section=$('line').checked=true;
  present();
}
$('across').onclick=()=>startSection(false);
$('recenter').onclick=()=>startSection(true);
for(const [id,key] of [['bearing','bearing'],['shift','shift'],['spanKm','length']]){
  $(id).oninput=()=>{if(data?.cross){data.cross[key]=+$(id).value;present();}};
}
for(const img of document.querySelectorAll('.mapFrame img')){
  img.onclick=e=>{
    if(!data?.cross)return;
    const rect=img.getBoundingClientRect();
    move((e.clientX-rect.left)/rect.width,(e.clientY-rect.top)/rect.height);
  };
}
$('cut').oninput=$('cursor').oninput=()=>{if(data)move(+$('cursor').value/1000,+$('cut').value/1000);};
chart.onclick=e=>{if(data)move((e.offsetX-10)/(chart.clientWidth-20),data.cut);};
$('peer').onclick=()=>{if(data&&other)select(other,true);};
$('views').onchange=e=>select(rows.find(r=>r.id===e.target.value));
for(const b of document.querySelectorAll('[data-place]'))b.onclick=()=>select(rows?.find(r=>r.window===b.dataset.place));
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>{if(data){data.mode=b.dataset.mode;present();}};
view.onpointerdown=e=>{
  if(!data||drag||e.button!==0)return;
  orbit(false);view.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY};
};
view.onpointermove=e=>{
  if(!data||drag?.id!==e.pointerId)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(!quick && Math.hypot(dx,dy)<3)return;
  quick=true;rotate(dx*.009,-dy*.008);
  drag.x=e.clientX;drag.y=e.clientY;
};
view.onpointerup=e=>{
  if(!data||drag?.id!==e.pointerId)return;
  const pos=!quick&&pick?.(e.offsetX,e.offsetY);
  if(pos)move(...pos);
  drag=null;quick=false;schedule();
};
view.onlostpointercapture=()=>{drag=null;quick=false;schedule();};
view.addEventListener('wheel',e=>{if(data){e.preventDefault();zoom(Math.exp(-e.deltaY*.001));}},{passive:false});
view.onkeydown=e=>{
  const arrows={ArrowUp:[0,.09],ArrowDown:[0,-.09],ArrowLeft:[-.12,0],ArrowRight:[.12,0]};
  if(data&&arrows[e.key]){e.preventDefault();orbit(false);rotate(...arrows[e.key]);}
};
new ResizeObserver(()=>{if(data){refreshProfile();schedule();}}).observe(view);
try{
  const [gallery,bounds,results]=await Promise.all(['gallery','footprints','echo-fields'].map(async key=>
    (await fetchOK('media/radar/'+key+'.json')).json()));
  rows=gallery.rows;boxes=new Map(bounds.windows.map(b=>[b.id,b]));echo=results;
  for(const row of rows)$('views').add(new Option(name(row)+' · '+side(row),row.id));
  $('views').disabled=false;
  await select(rows.find(r=>r.id===query.get('image')) || rows.find(r=>r.window==='PIA00149'));
}catch(error){$('status').textContent=canvasMessage;console.error(error);}
