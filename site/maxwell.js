/* North-up boxes in the corrected 1536 × 768 Magellan scene. See research/maxwell-scale. */
function maxwellAtlasLink(lang) {
  return "VENUS-01.html"+(lang==="en"?"?lang=en":"")+"#PIA00149";
}
function maxwellStudy(root, lang, focus, redraw) {
  "use strict";
  const t=(de,en)=>lang==="de"?de:en;
  const regions=[
    {box:[964,154,100,100], label:t("Pyramidenform","Pyramid shape"),
     note:t("Am unteren Ende des langen Streifens liegt ein kleines dunkles Dreieck. Ein heller Zwischenraum trennt die beiden Formen. Ob es ein Radarschatten ist, bleibt offen.",
       "A small dark triangle sits just below the long streak. A narrow bright gap separates them. A radar shadow is unconfirmed.")},
    {box:[904,270,184,144], label:t("Hörner","Horns"),
     note:t("Zwei helle Bögen erinnern an Hörner. Achte auf die Lücken im Verlauf und die feinen Linien daneben.",
       "Two bright arcs resemble horns. Look for gaps along the arcs and the fine lines beside them.")},
    {box:[998,446,84,84], label:"RX",
     note:t("Weiter südlich erinnern kurze schräge Striche an ein R und ein X. Ob sie zusammengehören, ist unklar.",
       "Farther south, short slanting marks resemble an R and an X. It is unclear whether they are connected.")}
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
    <div class="mx-tools">
      <div class="mx-filters" role="group" aria-label="${t("Filter der Nahansicht","Close-up filters")}"></div>
      <label class="mx-level">${t("Stärke","Strength")}
        <input type="range" min="0" max="100" step="1" value="70" aria-label="${t("Filterstärke","Filter strength")}">
        <output></output>
      </label>
    </div>
    <p class="mx-note" aria-live="polite"></p>
    <div class="mx-source"><span class="mx-hint"></span>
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
  const modes=[
    ["raw",t("Original","Original"),t("Ungefilterte Grauwerte im korrigierten Raster","Unfiltered values on the corrected grid")],
    ["contrast",t("Kontrast","Contrast"),t("Verstärkt Helligkeitsunterschiede","Increases brightness differences")],
    ["smooth",t("Glätten","Smooth"),t("Dämpft die Körnung im Radarbild","Reduces radar speckle")],
    ["edges",t("Kanten","Edges"),t("Türkis zeigt Helligkeitswechsel","Teal shows brightness changes")]
  ];
  const strength=get(".mx-level input"), percent=get(".mx-level output");
  const filters=get(".mx-filters"), hint=get(".mx-hint");
  let raw, selected=0, marked=true, enlarged=false, mode="contrast", analysis;

  // All filters use the same local, area-weighted FMAP values. No overlay or
  // result of a previous filter becomes input to another filter.
  function sample([x,y,w,h]) {
    const pixels=new Float32Array(w*h), ratio=3634/1536;
    for(let i=0;i<w;i++){
      const left=(x+i)*ratio, right=(x+i+1)*ratio;
      for(let j=0;j<h;j++){
        let grey=0;
        for(let u=Math.floor(left);u<right;u++){
          const overlap=Math.min(right,u+1)-Math.max(left,u);
          grey+=overlap*raw[4*((y+j)*3634+u)];
        }
        pixels[j*w+i]=grey/ratio;
      }
    }
    return {pixels,w,h};
  }
  function analyse(box){
    const patch=sample(box), {pixels,w,h}=patch;
    // Separable binomial blur with replicated borders. Measure the gradient
    // of the smoothed image, without thresholding or joining separate edges.
    const kernel=[1,4,6,4,1], soft=new Float32Array(w*h), edge=new Float32Array(w*h);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      let total=0;
      for(let k=-2;k<=2;k++){
        total+=kernel[k+2]*pixels[y*w+Math.min(w-1,Math.max(0,x+k))];
      }
      edge[y*w+x]=total/16;
    }
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      let total=0;
      for(let k=-2;k<=2;k++){
        total+=kernel[k+2]*edge[Math.min(h-1,Math.max(0,y+k))*w+x];
      }
      soft[y*w+x]=total/16;
    }
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const i=y*w+x;
      const dx=soft[x<w-1?i+1:i]-soft[x>0?i-1:i];
      const dy=soft[y<h-1?i+w:i]-soft[y>0?i-w:i];
      edge[i]=Math.hypot(dx,dy)/2;
    }
    return {...patch,soft,edge};
  }
  function paint(target, patch, km){
    const {w,h,pixels,soft,edge}=patch;
    const canvas=target.querySelector("canvas");
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
    const ctx=canvas.getContext("2d"), image=ctx.createImageData(w,h);
    const mix=mode==="raw"?0:Number(strength.value)/100;
    for(let i=0;i<pixels.length;i++){
      const dn=pixels[i];
      let v=dn, tint=0;
      if(target===scene)v=(dn-108)*255/113;
      else if(mix){
        const value=mode==="contrast"?dn:soft[i];
        const enhanced=127.5+(value-165)*(mode==="contrast"?4:5);
        v=dn+(enhanced-dn)*mix;
        if(mode==="edges"){
          tint=mix*Math.min(1,(edge[i]/8)**1.65);
          v*=1-.48*mix;
        }
      }
      const j=4*i;
      image.data[j]=v*(1-tint)+92*tint;
      image.data[j+1]=v*(1-tint)+248*tint;
      image.data[j+2]=v*(1-tint)+237*tint;
      image.data[j+3]=255;
    }
    ctx.putImageData(image,0,0);
    const scale=target.querySelector(".mx-scale");
    scale.style.width=(100*km/(.075*Math.max(w,h)))+"%";
    scale.textContent=km+" km";
  }
  function updateFilter(){
    strength.disabled=mode==="raw";
    percent.textContent=strength.disabled?"—":strength.value+" %";
    strength.setAttribute("aria-valuetext",strength.disabled?t("Aus","Off"):percent.textContent);
    for(const button of filters.children)button.setAttribute("aria-pressed",String(button.dataset.mode===mode));
    hint.textContent=modes.find(m=>m[0]===mode)[2];
    if(analysis)paint(detail,analysis,1);
  }
  for(const [key,name,description] of modes){
    const b=document.createElement("button");
    b.type="button";
    b.dataset.mode=key;
    b.textContent=name;
    b.title=description;
    b.onclick=()=>{mode=key;updateFilter()};
    filters.append(b);
  }
  strength.oninput=updateFilter;
  updateFilter();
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
    if(raw){
      analysis=analyse(region.box);
      paint(detail,analysis,1);
    }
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
      paint(scene,sample(extent),5);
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
