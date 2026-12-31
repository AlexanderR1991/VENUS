import {cellKm, scaleBar, orientation} from "./radar-scale.mjs?v=gyro1";

/* Each selection addresses one crop in one look. The opposite look keeps its coordinates. */
export function mount({summary,items},{t,el,fmt,side,peers,atlas,rows,patch,test,selectPatch,body}) {
  const view=(item,reverse=false)=>{
    const other=item.look==="Left"?"Right":"Left";
    return peers.get(item.id+"/"+(reverse?other:item.look));
  };
  const labels={
    baseline:t("Ursprüngliches Raster","Original grid"),
    recovered:t("Nach Filterkorrektur","Recovered by filtering"),
    offset:t("Versetztes Raster","Shifted grid"),
    unusual:t("Ungewöhnliche Textur","Unusual texture")
  };
  const valid=item=>{
    const row=view(item), {x,y,w,h,focus,reverse}=item;
    if(!row || Math.abs(row.shape[1]-w)>1 || row.shape[0]!==h ||
      !Object.hasOwn(labels,item.kind) || ![x,y,w,h,...focus].every(Number.isFinite) ||
      x<0 || y<0 || x+384>w || y+384>h || focus.length!==2 ||
      focus[0]<x+24 || focus[0]>x+360 || focus[1]<y+24 || focus[1]>y+360) return false;
    if(item.kind==="unusual") return Number.isFinite(item.distance) && reverse===null;
    return item.km.length===2 && item.angles.length===2 && [...item.km,...item.angles].every(Number.isFinite) &&
      (reverse===null || (view(item,true) && Number.isInteger(reverse) && reverse>=0 && reverse<=9));
  };
  const stable=items.filter(i=>i.kind!=="unusual");
  if(summary.views!==rows.length || summary.windows!==new Set(rows.map(r=>r.window)).size ||
     summary.stable!==stable.length || summary.unusual>rows.length || summary.unusual!==items.length-stable.length ||
     summary.extra!==stable.filter(i=>i.kind!=="baseline").length || !items.every(valid))
    throw Error("Inconsistent second look");
  // Count selections of the same pixels across all filters, separately for each look.
  const keyOf = i => JSON.stringify([i.id, i.look, ...i.focus]);
  const uses = new Map();
  for (const i of items) {
    const key = keyOf(i);
    uses.set(key, (uses.get(key) || 0) + 1);
  }
  const groups=[
    ["stable",t("Alle Richtungspaare","All direction pairs"), stable],
    ["missing",t("Ohne Gegenwert","Missing opposite test"),stable.filter(i=>i.reverse===null)],
    ["both",t("9/9 in beiden Blicken","9/9 in both looks"),stable.filter(i=>i.reverse===9)],
    ...Object.entries(labels).map(([key,title])=>[key,title,items.filter(i=>i.kind===key)])
  ].filter(g=>g[2].length);
  if(!groups.length){
    body.textContent=t("Keine vollständigen Ausschnitte verfügbar.","No complete patches available.");
    return;
  }
  const select=label=>{
    const s=el("select");
    s.setAttribute("aria-label",label);
    return s;
  };
  const group=select(t("Prüfung","Test")), crop=select(t("Ausschnitt","Patch"));
  for(const [key,name,list] of groups) group.add(new Option(name+" · "+fmt(list.length),key));
  const controls=el("div","look-controls"), result=el("div","look-result");
  result.setAttribute("aria-live","polite");
  const arrow=(direction,label,symbol)=>{
    const b=el("button","mode",symbol);
    b.type="button";
    b.setAttribute("aria-label",label);
    b.onclick=()=>{crop.selectedIndex+=direction; show()};
    return b;
  };
  const prev=arrow(-1,t("Voriger Ausschnitt","Previous patch"),"←");
  const next=arrow(1,t("Nächster Ausschnitt","Next patch"),"→");
  controls.append(group,crop,prev,next);
  const missing=summary.views-summary.unusual;
  const description=t(
    `In ${fmt(summary.stable)} Feldern wiederholt sich der Helligkeitskontrast in zwei Richtungen in allen neun überlappenden Teilbildern. Die erweiterte Suche erfasst ${fmt(summary.extra)} davon zusätzlich.`,
    `In ${fmt(summary.stable)} fields, brightness contrasts recur in two directions across all nine overlapping crops. The extended search accounts for ${fmt(summary.extra)} of these.`);
  const info=el("p","look-info",description);
  if(missing) info.append(t(
    ` Für ${fmt(missing)} von ${fmt(summary.views)} Ansichten fehlt ein vollständiges, auswertbares Feld mit 384 × 384 Pixeln.`,
    ` ${fmt(missing)} of ${fmt(summary.views)} views lack a complete, usable 384 × 384 pixel field.`));
  const source=el("a","",t("Messwerte (JSON)","Measurements (JSON)"));
  source.href="media/radar/second-look.json";
  const protocol=el("a","",t("Prüfprotokoll ↗","Review protocol ↗"));
  protocol.href="https://github.com/AlexanderR1991/VENUS/blob/main/research/review/second-look.md";
  info.append(" ",source," · ",protocol);
  // A texture and a direction pair can share a crop. Identify the test as well as the pixels.
  const keyFor=i=>[i.id,i.look,i.x,i.y,i.kind].join(".");
  const target=patch && items.find(i=>keyFor(i)===patch);
  if(target) group.value=groups.find(([key,,entries])=>key===test && entries.includes(target))?.[0] || target.kind;
  let list;
  function refresh(initial=false){
    list=groups[group.selectedIndex][2];
    crop.replaceChildren(...list.map((i,n)=>new Option(
      i.id+" · "+i.look[0]+" · "+i.x+", "+i.y, n)));
    if(initial && target) crop.selectedIndex=list.indexOf(target);
    else if(initial && group.value==="stable"){
      const a3=list.findIndex(i=>i.id==="PIA00149" && i.look==="Left" && i.x===768 && i.y===0);
      if(a3>=0) crop.selectedIndex=a3;
    }
    show();
  }
  function show(){
    const n=crop.selectedIndex, item=list[n], row=view(item), opposite=view(item,true);
    const {x,y,w,h,focus,kind,reverse}=item;
    prev.disabled=n===0;
    next.disabled=n===list.length-1;
    const figure=el("figure"), panel=el("div","look-readout");
    const preview=el("button","photo"), img=el("img"), canvas=el("span","look-canvas");
    preview.type="button";
    preview.style.setProperty("--frame",w+" / "+h);
    preview.setAttribute("aria-label",t("Prüffeld vergrößern","Enlarge field"));
    preview.setAttribute("aria-pressed","false");
    // The focus can cross into the corner when the 384 px crop fills the frame.
    function placeGyro(){
      const u=preview.classList.contains("zoomed")?(focus[0]-x)/384:focus[0]/w;
      preview.querySelector(".radar-gyro")?.classList.toggle("gyro-left",u>.7);
    }
    preview.onclick=()=>{
      const zoomed=preview.classList.toggle("zoomed");
      placeGyro();
      preview.setAttribute("aria-pressed",String(zoomed));
      preview.querySelector(".radar-scale")?.replaceWith(scaleBar((zoomed?384:w)*cellKm));
      canvas.style.width=zoomed?100*w/384+"%":"100%";
      canvas.style.transform=zoomed?"translate("+(-100*x/w)+"%,"+(-100*y/h)+"%)":"";
    };
    const mark=(cls,left,top,size)=>{
      const box=el("span",cls);
      box.setAttribute("aria-hidden","true");
      Object.assign(box.style,{left:100*left/w+"%",top:100*top/h+"%",width:100*size/w+"%",height:100*size/h+"%"});
      return box;
    };
    const field=mark("look-field",x,y,384);
    const local=mark("look-focus",focus[0]-24,focus[1]-24,48);
    const toggle=el("button","mode",t("Gegenblick","Opposite look"));
    const caption=el("figcaption","meta");
    const imageLink=el("a","",t("Aufnahme öffnen","Open image"));
    const atlasLink=el("a","",t("Gebiet im Atlas →","Area in atlas →"));
    const display=target=>{
      toggle.setAttribute("aria-pressed",String(target!==row));
      preview.replaceChildren(canvas,scaleBar((preview.classList.contains("zoomed")?384:w)*cellKm));
      canvas.replaceChildren(img,field,local);
      orientation(preview,target);
      placeGyro();
      imageLink.href="?image="+target.id;
      atlasLink.href=atlas(target.atlas);
      img.alt=item.id+" · "+side(target);
      [img.height,img.width]=target.shape;
      img.onerror=()=>preview.replaceChildren(el("span","unavailable",t("Vorschau fehlt","Preview unavailable")));
      img.src=target.image;
      caption.textContent=img.alt+" · "+t("Vorschau zum Zoomen antippen","Tap preview to zoom");
    };
    toggle.onclick=()=>display(toggle.getAttribute("aria-pressed")==="true"?row:opposite);
    display(row);
    figure.append(preview,caption);
    const fieldName=x%384===0 && y%384===0 ? String.fromCharCode(65+y/384)+(1+x/384) : null;
    const label=[fmt(n+1)+" / "+fmt(list.length),row.name?.[document.documentElement.lang],fieldName,labels[kind]];
    panel.append(el("p","meta",label.filter(Boolean).join(" · ")));
    if(kind==="unusual"){
      panel.append(el("h3","",t("Texturabstand ","Texture distance ")+fmt(item.distance)),
        el("p","",t("Von allen Feldern dieser Ansicht weicht dieses am stärksten von den Vergleichsbildern ab. Der Wert misst den Abstand zum fünftähnlichsten Feld.",
          "This patch has the most unusual texture in this view. The value measures distance to the fifth closest comparison patch.")));
    }else{
      const pairs=item.angles.map((a,j)=>fmt(a)+"° · "+fmt(item.km[j])+" km");
      panel.append(el("h3","",pairs.join("  /  ")),
        el("p","",t("Die Winkel und Abstände beschreiben Bildverschiebungen. Beim Gegenblick bleiben beide fest.",
          "Angles and distances describe image shifts. Both stay fixed in the opposite test.")),
        el("strong","",reverse===null?t("Kein auswertbarer Gegenblick im Feld","No usable opposite look for this field"):
          t("Gegenblick ","Opposite look ")+reverse+"/9"));
    }
    if(reverse===9) panel.append(el("p","",t(
      "9/9 in beiden Blicken zeigt wiederkehrenden Helligkeitskontrast. Dasselbe Band kann mehrfach zählen. Eine Objektzahl lässt sich daraus nicht ableiten.",
      "9/9 in both looks indicates recurring brightness contrast. A single band can register repeatedly. These results cannot tell us how many objects are present.")));
    const key=el("p","look-key",t("Türkis zeigt das Prüffeld (384 × 384 Pixel). Gold markiert, wo Helligkeit, Streuung und Bildrauheit im ersten Blick am stärksten abweichen (48 × 48 Pixel).",
      "Teal marks the 384 × 384 pixel field. Gold marks the largest local difference in brightness, variation and image roughness in the selected look (48 × 48 pixels)."));
    const links=el("div","look-links");
    if(opposite) links.append(toggle);
    const direct=el("a","patch-link",t("Link zum Ausschnitt","Link to patch"));
    selectPatch(keyFor(item),group.value===kind ? null : group.value,direct);
    links.append(imageLink,direct,atlasLink);
    panel.append(key);
    const count = uses.get(keyOf(item));
    if (count > 1) panel.append(el("p","look-repeat",t(
      `Das goldene Quadrat wurde in dieser Blickrichtung ${count}-mal ausgewählt. Alle Auswahlen zeigen dieselben 48 × 48 Pixel.`,
      `The gold square was selected ${count} times in this look. All selections cover the same 48 × 48 pixels.`)));
    panel.append(links);
    result.replaceChildren(figure,panel);
  }
  group.onchange=()=>refresh();
  crop.onchange=show;
  body.removeAttribute("role");
  body.replaceChildren(info,controls,result);
  refresh(true);
}
