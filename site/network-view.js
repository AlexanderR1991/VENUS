import {pixelScale} from "./radar-scale.mjs";

// A deliberately separate, optional layer. No analysis of thumbnails or annotated pairs.
const byId=id=>document.getElementById(id);
const t=(de,en)=>document.documentElement.lang==="de"?de:en;
const element=(tag,cls,label)=>{
  const e=document.createElement(tag);
  e.className=cls;
  if(label) e.textContent=label;
  return e;
};

function overlay(result) {
  const {w,h,bright,dark}=result;
  const canvas=element("canvas","net-overlay");
  canvas.width=w*2;
  canvas.height=h*2;
  canvas.setAttribute("aria-hidden","true");
  const ctx=canvas.getContext("2d");
  ctx.scale(2,2);
  // A dark hairline keeps tracks visible on bright terrain.
  for(const [g,color] of [[bright,"#45fff0"],[dark,"#ffb459"]]){
    for(const [span,ink] of [[2.6,"#08121ab0"],[1.4,color]]){
      ctx.fillStyle=ink;
      for(const i of g.pixels){
        ctx.fillRect(i%w+.5-span/2,Math.floor(i/w)+.5-span/2,span,span);
      }
    }
  }
  ctx.fillStyle="#fff";
  ctx.strokeStyle="#09121a";
  ctx.lineWidth=1.2;
  for(const g of [bright,dark]) for(const i of g.nodes){
    ctx.beginPath();
    ctx.arc(i%w+.5,Math.floor(i/w)+.5,2.8,0,Math.PI*2);
    ctx.stroke();
    ctx.fill();
  }
  return canvas;
}

function readImage(image, coarse, local) {
  const scale=Math.min(1,768/Math.max(image.naturalWidth,image.naturalHeight))/(coarse?2:1);
  const c=document.createElement("canvas");
  const w=c.width=Math.max(1,Math.round(image.naturalWidth*scale));
  const h=c.height=Math.max(1,Math.round(image.naturalHeight*scale));
  const ctx=c.getContext("2d");
  ctx.imageSmoothingQuality="high";
  ctx.drawImage(image,0,0,w,h);
  const rgba=ctx.getImageData(0,0,w,h).data;
  const samples=new Float32Array(w*h);
  for(let i=0;i<samples.length;i++){
    const p=i*4, grey=(rgba[p]*.2126+rgba[p+1]*.7152+rgba[p+2]*.0722);
    samples[i]=rgba[p+3]<255 || (!local && grey<8) ? NaN : grey;
  }
  return [samples,w,h];
}

function layer(toolbar, report, local=false) {
  const button=element("button","net-toggle",t("Liniennetz","Line network"));
  const coarse=element("button","net-scale",t("Gröber","Coarser"));
  button.type=coarse.type="button";
  button.setAttribute("aria-pressed","false");
  coarse.setAttribute("aria-pressed","false");
  const output=element("span","net-result");
  output.setAttribute("role","status");
  const legend=element("span","net-key");
  legend.append(element("span","net-light",t("Hell","Bright")),element("span","net-dark",t("Dunkel","Dark")));
  const note=element("span","net-note",local?
    t("Nur ein Formvergleich. Die Auflösung simuliert kein Alter.","Shape comparison only. Resolution does not simulate age."):
    t("Vorschau · Auch Brüche und Bildfehler bilden Netze. Kein Straßennachweis.",
      "Preview · Fractures and imaging artefacts can form networks. No evidence of roads."));
  const link=element("a","net-info",t("Methode ↗","Method ↗"));
  link.href="https://github.com/AlexanderR1991/VENUS/blob/main/research/review/networks.md";
  link.target="_blank";
  link.rel="noopener";
  report.append(coarse,legend,output,note,link);
  toolbar.append(button);
  let current=null, drawing=null, ticket=0, enabled=false, low=false;
  async function render(){
    const n=++ticket, image=current;
    drawing?.remove();
    drawing=null;
    button.hidden=!image;
    button.setAttribute("aria-pressed",String(enabled && !!image));
    report.hidden=!image||!enabled;
    if(report.hidden) return;
    output.textContent=t("Suche läuft …","Tracing …");
    const fresh=()=>n===ticket && image.isConnected;
    try{
      const [{network}]=await Promise.all([import("./radar-network.mjs"),image.decode()]);
      if(!fresh()) return;
      const result=network(...readImage(image,low,local));
      if(!result.total) {
        output.textContent=t("Kein auswertbares Feld","No usable region");
        return;
      }
      const {bright:b,dark:d,w,h}=result;
      drawing=overlay(result);
      image.after(drawing);
      const nodes=b.nodes.length+d.nodes.length, pairs=b.pairs+d.pairs;
      output.textContent=w+" × "+h+" px · "+t("Knoten ","Junctions ")+nodes+" · "+
        t("Flächenpaare ","Cell pairs ")+pairs;
    } catch {
      if(fresh()) output.textContent=t("Netz für dieses Bild nicht verfügbar.","Network unavailable for this image.");
    }
  }
  button.onclick=()=>{enabled=!enabled; render()};
  coarse.onclick=()=>{
    low=!low;
    coarse.setAttribute("aria-pressed",String(low));
    render();
  };
  return (image,on=enabled)=>{current=image;enabled=on;render()};
}

const frame=byId("frame");
if(frame){
  const toolbar=element("div","net-bar"), report=element("div","net-report");
  frame.before(toolbar);
  const show=layer(toolbar,report);
  toolbar.append(report);
  const update=()=>{
    const image=frame.querySelector(".photo img");
    toolbar.hidden=!image;
    show(image);
  };
  new MutationObserver(update).observe(frame,{childList:true});
  const toggle=toolbar.querySelector(".net-toggle");
  toggle.addEventListener("click",()=>frame.dispatchEvent(new CustomEvent("networkchange",{
    detail:toggle.getAttribute("aria-pressed")==="true"
  })));
  if(new URLSearchParams(location.search).get("net")==="1" || frame.dataset.network==="1") show(null,true);
  update();
}

const radar=byId("radar-image");
if(radar){
  const toolbar=byId("radar-lines-toggle").parentElement;
  const report=element("div","net-report");
  toolbar.after(report);
  const show=layer(toolbar,report);
  const update=()=>show(byId("radar-plot").classList.contains("context")?null:radar);
  new MutationObserver(update).observe(radar,{attributes:true,attributeFilter:["src"]});
  update();
}

const local=byId("net-file");
if(local){
  if(location.hash==="#network") byId("network").open=true;
  const box=byId("net-comparison"), image=byId("net-reference"), error=byId("net-error");
  const show=layer(byId("net-local-bar"),byId("net-local-report"),true);
  let url;
  function reset(){
    show(null,false);
    box.hidden=true;
    box.querySelector(".radar-scale")?.remove();
    image.removeAttribute("src");
    if(url) URL.revokeObjectURL(url);
    url=null;
    error.textContent="";
    local.value="";
  }
  byId("net-clear").onclick=()=>{reset();local.focus()};
  local.onchange=async()=>{
    const file=local.files[0];
    if(!file) return;
    reset();
    if(!["image/jpeg","image/png","image/webp"].includes(file.type)){
      error.textContent=t("Bitte JPG, PNG oder WebP wählen.","Choose a JPG, PNG or WebP.");
      return;
    }
    const source=url=URL.createObjectURL(file);
    image.src=source;
    try{
      await image.decode();
      if(source!==url) return;
      pixelScale(image);
      box.hidden=false;
      show(image,true);
    }catch{
      if(source!==url) return;
      reset();
      error.textContent=t("Bild nicht lesbar.","Unable to read image.");
    }
  };
}
