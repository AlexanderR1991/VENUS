const $=id=>document.getElementById(id);
const de=document.documentElement.lang==="de";
document.querySelector(".a3-actions").hidden=false;
for(const id of ["switch","mark","magnify"]){
  const button=$(id);
  button.addEventListener("click",()=>{
    const active=button.getAttribute("aria-pressed")!=="true";
    button.setAttribute("aria-pressed",String(active));
    const target=$(button.getAttribute("aria-controls"));
    if(id==="magnify"){
      target.classList.toggle("inspect",active);
      document.querySelector(".crop span").textContent=active?"N ↑  ·  12 km":(de?"N ↑  ·  28,8 km":"N ↑  ·  28.8 km");
    }else target.toggleAttribute("hidden",!active);
  });
}
const copy=$("copy");
if(navigator.clipboard){
  copy.hidden=false;
  copy.addEventListener("click",async()=>{
    try{
      await navigator.clipboard.writeText("65.13706° N, 6.32226° E");
      $("status").textContent=de?"Koordinaten kopiert.":"Coordinates copied.";
    }catch{
      $("status").textContent=de?"Zum Kopieren die Koordinaten markieren.":"Select the coordinates to copy them.";
    }
  });
}
const viewer=$("viewer"),image=$("large"),zoom=$("zoom"),plate=image.parentElement;
function resize(actual){
  image.classList.toggle("actual",actual);
  zoom.setAttribute("aria-pressed",String(actual));
  zoom.textContent=actual?(de?"Einpassen":"Fit"):"+";
  zoom.setAttribute("aria-label",actual?zoom.textContent:(de?"Vergrößern":"Enlarge"));
}
for(const a of document.querySelectorAll("[data-view]")){
  if(typeof viewer.showModal!=="function")continue;
  a.addEventListener("click",event=>{
    if(event.ctrlKey||event.metaKey||event.altKey||event.shiftKey)return;
    event.preventDefault();
    const map=a.dataset.view!=="home",regional=a.dataset.view==="strip";
    image.className=map?"map":"";
    image.src=a.href;
    image.alt=regional?$("strip").alt:document.querySelector(map?".terrain img":".origin img").alt;
    $("caption").textContent=map?(regional?$("strip").alt:"Maxwell Montes")+" · NASA/JPL · USGS":"Hans Jelitto · P5 · 23 · CC BY-NC-SA 4.0";
    resize(false);
    viewer.showModal();
    plate.scrollTo(0,0);
  });
}
function changeZoom(event){
  const box=image.getBoundingClientRect();
  const x=event.target===image?(event.clientX-box.left)/box.width:.5;
  const y=event.target===image?(event.clientY-box.top)/box.height:.5;
  resize(!image.classList.contains("actual"));
  plate.scrollTo(x*image.clientWidth-plate.clientWidth/2,y*image.clientHeight-plate.clientHeight/2);
}
zoom.addEventListener("click",changeZoom);
image.addEventListener("click",changeZoom);
$("close").addEventListener("click",()=>viewer.close());
viewer.addEventListener("click",e=>{if(e.target===viewer)viewer.close()});
const lang=document.querySelector(".lang");
function syncLanguageLink(){lang.hash=location.hash}
window.addEventListener("hashchange",syncLanguageLink);
syncLanguageLink();
