const $=id=>document.getElementById(id);
const de=document.documentElement.lang==="de";
const toggle=$("switch");
toggle.hidden=false;
toggle.addEventListener("click",()=>{
  const visible=toggle.getAttribute("aria-pressed")!=="true";
  toggle.setAttribute("aria-pressed",String(visible));
  $("shifts").toggleAttribute("hidden",!visible);
});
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
    const map=a.dataset.view==="map";
    image.className=map?"map":"";
    image.src=a.href;
    image.alt=document.querySelector(map?".terrain img":".origin img").alt;
    $("caption").textContent=map?"Maxwell Montes · NASA/JPL · USGS":"Hans Jelitto · P5 · 23 · CC BY-NC-SA 4.0";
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
