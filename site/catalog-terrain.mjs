// One renderer for the open catalogue dialog. The list itself never loads GTDR tiles.
import {clamp, fetchOK, radar, topography} from "./terrain-model.mjs";
import {mesh, paint} from "./terrain-view.mjs?v=marks1";

const initial = () => ({yaw:.26, tilt:Math.PI*.29, zoom:1, ex:1});
let footprints;
async function windowFor(row){
  if(!footprints) footprints=fetchOK("media/radar/footprints.json")
    .then(r=>r.json()).then(d=>new Map(d.windows.map(b=>[b.id,b])))
    .catch(error=>{footprints=null;throw error});
  const b=(await footprints).get(row.window);
  if(!b || b.width!==row.shape[1] || b.height!==row.shape[0]) throw Error("FMAP bounds");
  return b;
}

// Paint picks in map coordinates. They move with the mesh and have no influence on heights.
function marks(row,pick,special){
  if(!row.point && !pick) return null;
  const c=document.createElement("canvas");
  const w=c.width=row.shape[1], h=c.height=row.shape[0];
  const ctx=c.getContext("2d");
  const blue="#82d5ff";
  let colour=blue;
  if(pick?.previewCorners || pick?.previewEndpoints){
    const [pw,ph]=pick.previewSize;
    for(const [x,y] of pick.previewCorners || pick.previewEndpoints)
      ctx.lineTo((x+.5)*w/pw,(y+.5)*h/ph);
    if(pick.previewCorners) ctx.closePath();
    ctx.setLineDash([12,6]);
  }else if(pick?.subject==="dot-matrix"){
    for(const [x,y] of pick.points){
      ctx.moveTo(x+7.5,y+.5);
      ctx.arc(x+.5,y+.5,7,0,Math.PI*2);
    }
  }else if(row.point){
    const x=row.point[0]*w/1000, y=row.point[1]*h/1000;
    ctx.arc(x,y,.065*w,0,Math.PI*2);
    colour="#ffcc78";
    if(special){
      colour=ctx.createLinearGradient(x-.065*w,y,x+.065*w,y);
      ["#ff94bf","#ffcd79","#a7f499","#7edfff","#be9afe"].forEach((v,i)=>colour.addColorStop(i/4,v));
    }
  }else return null;
  for(const [stroke,size] of [["#05121d",.0054],[colour,.0032]]){
    ctx.strokeStyle=stroke;
    ctx.lineWidth=w*size;
    ctx.stroke();
  }
  return ctx.getImageData(0,0,w,h);
}

export function catalogTerrain(modal,{el,t}){
  const frame=modal.querySelector("#frame");
  const tools=el("div","view-tools"), modes=el("div","terrain-modes"), stage=el("div","terrain-stage");
  const canvas=el("canvas"), notice=el("span","terrain-notice");
  const meter=el("span","terrain-meter"), buttons=el("div","terrain-buttons");
  const hint=el("span","terrain-hint",t("Ziehen zum Drehen und Kippen","Drag to rotate and tilt"));
  function button(parent,id,label,help){
    const b=el("button","",label);
    b.type="button";b.id=id;
    b.title=help;
    b.setAttribute("aria-label",help);
    parent.append(b);
    return b;
  }
  const three=button(modes,"view-3d","3D",t("3D · Gelände drehen","3D · Rotate terrain"));
  const flat=button(modes,"view-flat","2D",t("2D · Radarbild von oben","2D · Original radar view"));
  const height=button(buttons,"view-relief","",t("Höhenüberhöhung umschalten","Toggle height exaggeration"));
  const minus=button(buttons,"view-out","−",t("Verkleinern","Zoom out"));
  const plus=button(buttons,"view-in","+",t("Vergrößern","Zoom in"));
  const reset=button(buttons,"view-reset","↺",t("Schrägansicht zurücksetzen","Reset oblique view"));
  canvas.id="catalog-surface";
  canvas.tabIndex=0;
  canvas.setAttribute("aria-label",t("Gelände mit Maus, Finger oder Pfeiltasten drehen und kippen","Drag or use arrow keys to rotate and tilt the terrain"));
  notice.setAttribute("role","status");
  tools.append(modes,notice,hint);
  stage.hidden=true;
  stage.append(canvas,meter,buttons);
  frame.before(tools);
  frame.after(stage);
  let current,restore,session,scene,drag,raf=0,ticket=0,wanted=true;
  function display(visible,message=""){
    frame.hidden=visible;
    stage.hidden=!visible;
    modal.classList.toggle("terrain-on",visible);
    three.setAttribute("aria-pressed",String(visible));
    flat.setAttribute("aria-pressed",String(!visible));
    notice.textContent=message;
    notice.hidden=!message;
    hint.hidden=!visible;
  }
  function stop(){
    ticket++;
    if(raf) cancelAnimationFrame(raf);
    raf=0;drag=null;scene=null;
    delete canvas.dataset.image;
    display(false);
  }
  function draw(){
    raf=0;
    if(!scene || !modal.open || stage.hidden) return;
    const {camera}=scene;
    paint(canvas,scene,!!drag);
    canvas.dataset.image=current.row.id;
    const angle=Math.round(camera.tilt*180/Math.PI);
    meter.textContent=angle+"° · "+t("Radar + Relief","Radar + terrain");
    height.textContent=t("Höhe ","Height ")+camera.ex+"×";
    height.title=camera.ex===1 ? t("Höhen sechsfach überhöhen","Exaggerate heights 6×") :
                               t("Zurück zum Originalmaß","Restore true scale");
    height.setAttribute("aria-label",height.textContent+" · "+height.title);
    height.setAttribute("aria-pressed",String(camera.ex!==1));
    minus.disabled=camera.zoom<=.65;
    plus.disabled=camera.zoom>=3;
  }
  function schedule(){
    if(!raf && scene) raf=requestAnimationFrame(draw);
  }
  new ResizeObserver(schedule).observe(canvas);
  async function load(){
    stop();
    if(!wanted || !current) return;
    const id=ticket, {row,pick,special}=current;
    display(false,t("Gelände lädt …","Loading terrain …"));
    try{
      const b=await windowFor(row);
      if(id!==ticket) return;
      if(!session.surface) session.surface=topography(b).then(model=>{
        if(!model.n) throw Error("Missing elevations");
        return {model,geometry:mesh(model)};
      });
      const [surface,texture]=await Promise.all([session.surface,radar(row)]);
      if(id!==ticket || !modal.open) return;
      scene={...surface,texture,camera:session.camera,focus:session.focus,mode:"mix",
             ink:marks(row,pick,special)};
      display(true);
      draw();
    }catch(error){
      if(id!==ticket) return;
      session.surface=null;
      stop();
      display(false,t("3D nicht verfügbar · 2D aktiv","3D unavailable · Showing 2D"));
      console.warn("Catalogue terrain",error);
    }
  }
  function show(row,pick,special,overview){
    current=row ? {row,pick,special} : null;
    restore=overview;
    load();
  }
  function begin(row,network,point){
    const net=modal.querySelector(".net-bar");
    if(net && net.parentElement!==tools) modes.after(net);
    if(session?.key!==row.window){
      // Same 0-based FMAP cell centre as the reading panel, including manual picks.
      const focus=point ? [(point[0]+.5)/row.shape[1],(point[1]+.5)/row.shape[0]] :
                          row.point?.map(v=>v/1000);
      session={key:row.window,camera:initial(),focus};
    }
    wanted=!network;
  }
  function original(){ wanted=false;stop(); }
  three.onclick=()=>{
    if(!stage.hidden) return;
    const net=tools.querySelector(".net-toggle");
    if(frame.dataset.network==="1") net?.click();
    wanted=true;
    if(!current) restore();
    else load();
  };
  flat.onclick=original;
  height.onclick=()=>{session.camera.ex=session.camera.ex===1?6:1;schedule()};
  function zoom(k){const cam=session.camera;cam.zoom=clamp(cam.zoom*k,.65,3);schedule()}
  plus.onclick=()=>zoom(1.25);
  minus.onclick=()=>zoom(.8);
  reset.onclick=()=>{Object.assign(session.camera,initial());schedule()};
  function turn(dx,dy){
    const c=session.camera;
    c.yaw+=dx;
    c.tilt=clamp(c.tilt+dy,.14,Math.PI/2);
    schedule();
  }
  canvas.onpointerdown=e=>{
    if(!scene || drag || e.button!==0) return;
    canvas.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.clientX,y:e.clientY};
  };
  canvas.onpointermove=e=>{
    if(!drag || drag.id!==e.pointerId) return;
    turn((e.clientX-drag.x)*Math.PI/canvas.clientWidth,
         (drag.y-e.clientY)*1.7/canvas.clientHeight);
    drag.x=e.clientX;drag.y=e.clientY;
  };
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>{
    if(drag?.id===e.pointerId){drag=null;schedule()}
  };
  canvas.onkeydown=e=>{
    const moves={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.09],ArrowDown:[0,-.09]};
    if(!Object.hasOwn(moves,e.key) && !["Home","+","-","="].includes(e.key)) return;
    e.stopPropagation();e.preventDefault();
    if(e.key==="Home") reset.click();
    else if(moves[e.key]) turn(...moves[e.key]);
    else zoom(e.key==="-" ? .8 : 1.25);
  };
  return {begin,show,original,close(){stop();current=restore=session=null}};
}
