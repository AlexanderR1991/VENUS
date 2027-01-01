import {clamp} from './terrain-model.mjs';
import {ovda, preset, section, shiftLimits} from './terrain-section.mjs';

const $=id=>document.getElementById(id);
const sea='#83ebd9',sand='#ffc58c';

function overlay(svg,model,cut,state,origin) {
  const width=svg.clientWidth,height=svg.clientHeight;
  const scale=width/model.width;
  const xy=([u,v])=>[u*width,v*height];
  const [x,y]=xy(cut.center);
  svg.replaceChildren();
  function add(tag,attrs){
    const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
    svg.append(node);
    return node;
  }
  if(origin){
    const [cx,cy]=xy([origin.u,origin.v]);
    add('circle',{cx,cy,r:7.5*scale,fill:'none',stroke:'#ffcc7c','stroke-width':1.4,'stroke-dasharray':'4 3'});
  }
  if(state.foot) add('circle',{cx:x,cy:y,r:state.foot*scale/2,fill:sand,'fill-opacity':.14,stroke:sand,'stroke-width':1.5});
  if(!state.section)return;
  const [x1,y1]=xy(cut.start),[x2,y2]=xy(cut.end);
  for(const [stroke,w] of [['#061219',4],[sea,2]]) add('line',{x1,y1,x2,y2,stroke,'stroke-width':w});
  add('circle',{cx:x,cy:y,r:3.5,fill:sand,stroke:'#061219','stroke-width':1.5});
  for(const [cx,cy,label] of [[x1,y1,'A'],[x2,y2,'B']]){
    if(cx<0 || cy<0 || cx>width || cy>height)continue;
    const ax=clamp(cx,10,width-10),ay=clamp(cy,10,height-10);
    add('circle',{cx:ax,cy:ay,r:9,fill:'#061219',stroke:sea});
    add('text',{x:ax,y:ay+4,'text-anchor':'middle',fill:sea,'font-size':12,'font-family':'monospace'}).textContent=label;
  }
}

function plot(canvas,cut,fmt,t,metres){
  const w=canvas.clientWidth,h=canvas.clientHeight,ratio=Math.min(devicePixelRatio,2);
  canvas.width=w*ratio;canvas.height=h*ratio;
  const g=canvas.getContext('2d');g.scale(ratio,ratio);
  const {a,mid,b}=cut.primary;
  canvas.setAttribute('aria-label','A '+metres(a)+t(', Mitte ',', centre ')+metres(mid)+', B '+metres(b));
  const values=cut.lines.flatMap(l=>l.z).filter(Number.isFinite);
  g.font='12px monospace';g.fillStyle='#bdccd2';
  if(!values.length){g.fillText(t('Keine Höhendaten','No elevations'),8,h/2);return;}
  const low=Math.min(...values), high=Math.max(...values);
  const base=(high+low)/2,range=Math.max(10,high-low);
  const X=f=>62+(w-76)*f, Y=z=>16+(h-48)*(.5-(z-base)/range);
  for(const s of [-.5,0,.5]){
    const z=base+range*s;
    g.beginPath();g.strokeStyle='#34444c';g.moveTo(X(0),Y(z));g.lineTo(X(1),Y(z));g.stroke();
    g.textAlign='right';g.fillText(fmt(z)+' m',X(0)-7,Y(z)+4);
  }
  for(const [i,label] of ['A · 0',String(cut.length/2),'B · '+cut.length].entries()){
    g.textAlign=['left','center','right'][i];
    g.fillText(label+' km',X(i/2),h-7);
  }
  for(const line of [...cut.lines.filter(l=>l.offset),cut.primary]){
    g.beginPath();g.lineWidth=line.offset?1.25:2.5;
    g.strokeStyle=line.offset?'#8a9da8':sea;
    g.setLineDash(line.offset?[4,4]:[]);
    let active=false;
    line.z.forEach((v,i)=>{
      if(!Number.isFinite(v)){active=false;return;}
      const x=X(i/(line.z.length-1));
      if(active)g.lineTo(x,Y(v));else g.moveTo(x,Y(v));
      active=true;
    });
    g.stroke();
  }
  g.fillStyle=sand;
  [a,mid,b].forEach((z,i)=>{
    if(!Number.isFinite(z))return;
    g.beginPath();g.arc(X(i/2),Y(z),3.7,0,Math.PI*2);g.fill();
  });
}

export function renderCut(state,current,peer,joint,t,fmt,metres){
  const m=state.model,c=state.cross;
  const [min,max]=shiftLimits(m,c);
  c.shift=clamp(c.shift,min,max);
  const cut=state.transect=section(m,c);
  [state.cursor,state.cut]=cut.center;
  const {primary:p,same,available}=cut;
  $('bearing').value=c.bearing;$('deg').textContent=c.bearing+'°';
  $('spanKm').value=c.length;
  Object.assign($('shift'),{min,max,value:c.shift,disabled:min===max});
  $('offset').textContent=(c.shift>0?'+':'')+fmt(c.shift,1)+' km';
  const origin=preset(current), isOvda=current.window===ovda;
  $('compareMaps').classList.toggle('single',!peer);
  for(const side of ['Left','Right']){
    const row=current.side===side?current:peer;
    const img=$('map'+side);
    img.closest('figure').hidden=!row;
    if(!row){img.removeAttribute('src');continue;}
    if(img.getAttribute('src')!==row.image)img.src=row.image;
    img.alt=current.window+' · '+$('label'+side).textContent;
    const frame=img.parentElement;
    frame.style.aspectRatio=m.width+'/'+m.depth;
    overlay(frame.querySelector('svg'),m,cut,state,isOvda?origin:null);
  }
  const status=!peer?t('Kein Gegenblick vorhanden.','No opposite look available.'):
    !joint?t('Nur lokal vergleichbar. Die gemeinsame Abdeckung ist nicht gesichert.','Local comparison only. Shared coverage is unconfirmed.'):
    t('Gleiche Kartenposition. Reliefversatz und Bildlücken sind möglich.','Same map position. Relief displacement and missing pixels are possible.');
  $('pairNote').textContent=(isOvda?t('Gestrichelt · ursprünglicher Kreis, Ø etwa 15 km. ','Dashed circle · original marker, about 15 km across. '):'')+status;
  $('delta').textContent='A '+metres(p.a)+'  ·  B '+metres(p.b)+(p.complete?'  ·  Δ '+(p.delta>0?'+':'')+metres(p.delta):'');
  const phrases={
    gap:t('Schnitt unvollständig','Incomplete section'),
    low:t('Mitte tiefer als beide Enden','Centre below both ends'),
    high:t('Mitte höher als beide Enden','Centre above both ends'),
    up:t('Anstieg von A nach B','Rise from A to B'),
    down:t('Gefälle von A nach B','Fall from A to B'),
    level:t('Enden etwa gleich hoch','Ends at similar heights')
  };
  $('landform').textContent=phrases[p.shape];
  $('consistency').textContent=!p.complete?
    t('Bildrand oder Höhenlücke. Versetze oder drehe den Schnitt.','Map edge or missing heights. Move or rotate the section.'):
    available ? t(same+' von '+available+' vollständigen Nachbarschnitten zeigen dasselbe Muster aus Anfang, Mitte und Ende.',
      same+' of '+available+' complete neighbouring sections share this three-point pattern.'):
      t('Keine vollständigen Nachbarschnitte.','No complete neighbouring sections.');
  plot($('crossPlot'),cut,fmt,t,metres);
  const valid=p.z.filter(Number.isFinite);
  return valid.length?[Math.min(...valid),Math.max(...valid)]:null;
}
