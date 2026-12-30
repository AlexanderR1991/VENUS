/* North-up boxes in the corrected 1536 × 768 Magellan scene. See research/maxwell-scale. */
function maxwellAtlasLink(lang) {
  return "VENUS-01.html"+(lang==="en"?"?lang=en":"")+"#PIA00149";
}
function maxwellStudy(root, lang, focus, redraw) {
  "use strict";
  const t=(de,en)=>lang==="de"?de:en;
  const regions=[
    {box:[979,154,66,83], label:t("Pyramidenform","Pyramid shape"),
     note:t("Oben in A3 laufen zwei dunkle Streifen schräg nach unten. Die rechte Kontrastkante des längeren Streifens misst etwa 3,3 km. Ein Radarschatten ist unbestätigt.",
       "At the top, two dark streaks in A3 slope down to the right. The right edge of the longer streak spans about 3.3 km. A radar shadow is unconfirmed.")},
    {box:[922,247,169,123], label:t("Hörner","Horns"),
     note:t("In der Mitte erinnern zwei gebogene Ränder an Hörner. Zwischen den hellen Abschnitten bleiben Lücken.",
       "In the middle, two curved rims resemble horns. Look for gaps between the bright segments.")},
    {box:[1023,473,47,38], label:"RX",
     note:t("Südlich von A3 ähneln kurze schräge Striche einem R und einem X. Schrift lässt sich daraus nicht ableiten.",
       "South of A3, short slanting marks resemble an R and an X. They do not establish the presence of writing.")},
    {box:[1178,257,54,54], label:t("Keil","Wedge"),
     note:t("Östlich von A3 liegt ein eigener dunkler Keil. Zwischen seinen äußersten Messpunkten liegen rund 3,5 km.",
       "A separate dark wedge lies east of A3. Its two measurement points are about 3.5 km apart.")},
    {box:[1149,138,76,108], label:t("Knick","Bend"),
     note:t("Ein heller Streifen knickt oberhalb des Keils ab. Verfolge beide Ränder bis in die dunklere Umgebung.",
       "A bright band bends above the wedge. Follow its edges into the darker terrain.")}
  ];
  const extent=[854,124,420,420], side=extent[2];
  root.classList.add("maxwell-study");
  root.innerHTML=`
    <div class="mx-heading">
      <strong>${t("Muster bei Maxwell Montes","Patterns at Maxwell Montes")}</strong>
      <button type="button" class="mx-toggle" aria-pressed="true">${t("Markierungen","Marks")}</button>
    </div>
    <div class="mx-pair">
      <div class="mx-scene">
        <canvas role="img" aria-label="${t("Maxwell Montes von Nord nach Süd, mit Gelände östlich von A3","Maxwell Montes from north to south, including terrain east of A3")}"></canvas>
        <div class="mx-frames"></div>
        <span class="mx-scale"></span>
      </div>
      <button type="button" class="mx-detail" aria-pressed="false">
        <canvas aria-hidden="true"></canvas>
        <span class="mx-scale"></span>
        <span class="mx-expand" aria-hidden="true">⤢</span>
      </button>
    </div>
    <div class="mx-options" role="group" aria-label="${t("Ausschnitt wählen","Select a detail")}"></div>
    <p class="mx-note" aria-live="polite"></p>
    <div class="mx-source"><span>${t("FMAP · Kontrast verstärkt","FMAP · Enhanced contrast")}</span>
      <a target="_blank" rel="noopener" href="https://github.com/AlexanderR1991/VENUS/tree/main/research/maxwell-scale">${t("Messpunkte","Measurements")} ↗</a>
    </div>`;
  const get=selector=>root.querySelector(selector);
  if(!focus){
    const link=document.createElement("a");
    link.href=maxwellAtlasLink(lang);
    link.textContent=t("3D-Atlas","3D Atlas")+" ↗";
    get(".mx-source").append(link);
  }
  const scene=get(".mx-scene"), detail=get(".mx-detail"), frames=get(".mx-frames");
  const mark=get(".mx-toggle"), options=get(".mx-options");
  let raw, selected=0, marked=true, enlarged=false;
  // Area-weighted horizontal sampling as in research/maxwell-scale.
  function crop(target, [x,y,w,h], km) {
    const canvas=target.querySelector("canvas");
    canvas.width=w;canvas.height=h;
    const g=canvas.getContext("2d"), image=g.createImageData(w,h);
    const [lo,hi]=target===detail&&selected<3?[122,208]:[108,221];
    const ratio=3634/1536;
    for(let i=0;i<w;i++){
      const left=(x+i)*ratio, right=(x+i+1)*ratio;
      for(let j=0;j<h;j++){
        let grey=0;
        for(let u=Math.floor(left);u<right;u++){
          const overlap=Math.min(right,u+1)-Math.max(left,u);
          grey+=overlap*raw[4*((y+j)*3634+u)];
        }
        const index=4*(j*w+i);
        const dn=(grey/ratio-lo)*255/(hi-lo);
        image.data.fill(dn,index,index+3);
        image.data[index+3]=255;
      }
    }
    g.putImageData(image,0,0);
    const scale=target.querySelector(".mx-scale");
    scale.style.width=(100*km/(.075*Math.max(w,h)))+"%";
    scale.textContent=km+" km";
  }
  function expand(value){
    enlarged=value;
    root.classList.toggle("mx-large",value);
    detail.setAttribute("aria-pressed",String(value));
    detail.setAttribute("aria-label",t("Detail vergrößern","Enlarge detail")+" · "+regions[selected].label);
    get(".mx-expand").textContent=value?"⤡":"⤢";
  }
  function choose(i,move=true){
    selected=i;
    const region=regions[i];
    for(const group of [frames,options]){
      [...group.children].forEach((el,k)=>el.setAttribute("aria-pressed",String(k===i)));
    }
    if(raw)crop(detail,region.box,1);
    get(".mx-note").textContent=region.note;
    expand(enlarged);
    if(move)focus?.(region.box);
  }
  function setMarks(value){
    marked=value;
    frames.hidden=!value;
    mark.setAttribute("aria-pressed",String(value));
    redraw?.();
  }
  regions.forEach((region,i)=>{
    const [x,y,w,h]=region.box;
    const button=document.createElement("button");
    button.type="button";
    button.textContent=region.label;
    button.onclick=()=>choose(i);
    options.append(button);
    const area=document.createElement("button");
    area.type="button";
    area.setAttribute("aria-label",region.label);
    area.title=region.label;
    const num=document.createElement("span");
    num.textContent=i+1;
    area.append(num);
    Object.assign(area.style,{left:100*(x-extent[0])/side+"%",top:100*(y-extent[1])/side+"%",
      width:100*w/side+"%",height:100*h/side+"%"});
    area.onclick=()=>choose(i);
    frames.append(area);
  });
  mark.onclick=()=>setMarks(!marked);
  detail.onclick=()=>expand(!enlarged);
  return {
    load(pixels){
      if(pixels.length!==3634*768*4)throw Error("Maxwell FMAP size");
      raw=pixels;
      crop(scene,extent,5);
      choose(selected,false);
    },
    setMarks,
    get extent(){return extent},
    get boxes(){return marked?regions.map(r=>r.box):[]},
    get labels(){return regions.map(r=>r.label)},
    get active(){return selected},
    choose
  };
}

// Both the A3 lightbox and the live globe reuse the original lossless strip.
let maxwellData;
function mountMaxwell(root) {
  const panel=maxwellStudy(root,document.documentElement.lang);
  if(!maxwellData){
    maxwellData=(async()=>{
      const img=new Image();
      img.src="media/maxwell-montes.png";
      await img.decode();
      if(img.naturalWidth!==3634||img.naturalHeight!==768)throw Error("Maxwell FMAP size");
      const c=document.createElement("canvas");
      c.width=3634;c.height=768;
      const ctx=c.getContext("2d");
      ctx.drawImage(img,0,0);
      return ctx.getImageData(0,0,c.width,c.height).data;
    })();
  }
  maxwellData.then(pixels=>panel.load(pixels)).catch(()=>{
    maxwellData=null;
    root.textContent=document.documentElement.lang==="de"?
      "Die Maxwell-Ausschnitte konnten nicht geladen werden.":"Maxwell close-ups could not be loaded.";
  });
  return panel;
}

(function attachMaxwell(){
  const selection=document.getElementById("selection");
  if(!selection)return; // The offline viewer supplies its own decoded strip.
  const allowed=new Set(["radar:PIA00149","direction:PIA00149-A3","finding:PIA00149-direction-A3","pyramid:PIA00149"]);
  const radar=document.getElementById("radar-panel");
  const fmap=document.getElementById("radar-fmap");
  const marks=document.getElementById("radar-lines-toggle");
  const host=document.createElement("div");
  host.id="mx-atlas";host.hidden=true;
  radar.before(host);
  let reader;
  function sync(){
    const key=selection.dataset.key, isRadar=key==="radar:PIA00149";
    if(isRadar)document.getElementById("radar-atlas").href=maxwellAtlasLink(document.documentElement.lang);
    host.hidden=!allowed.has(key)||(isRadar&&fmap.getAttribute("aria-pressed")!=="true");
    if(host.hidden)return;
    if(!reader)reader=mountMaxwell(host);
    if(isRadar)reader.setMarks(marks.getAttribute("aria-pressed")==="true");
  }
  const observer=new MutationObserver(sync);
  observer.observe(selection,{attributes:true,attributeFilter:["data-key"]});
  for(const node of [fmap,marks])observer.observe(node,{attributes:true,attributeFilter:["aria-pressed"]});
  sync();
})();
