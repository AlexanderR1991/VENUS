import {cellKm, scaleBar, detailScales, orientation} from "./radar-scale.mjs?v=gyro1";
import {specials} from "./specials.mjs";

/* One row per available look. Priorities belong to measurements in that look. */
(async function(){
  "use strict";
  const lang = document.documentElement.lang, de = lang === "de";
  const t = (a,b) => de ? a : b;
  const $ = id => document.getElementById(id);
  const el = (tag, cls, text) => {
    const n=document.createElement(tag);
    if(cls) n.className=cls;
    if(text) n.textContent=text;
    return n;
  };
  const title = r => r.name?.[lang] || r.window;
  const side = r => r.side==="Left" ? t("Linksblick","Left look") : t("Rechtsblick","Right look");
  const jobName = s => s==="legacy" ? t("Frühere Gebiete","Earlier regions") : s;
  const fmt = n => new Intl.NumberFormat(lang).format(n);
  const atlas = key => t("./","en.html")+"?punkt="+encodeURIComponent(key)+"#radar";
  const query = $("query"), run = $("run"), order = $("order"), flagged = $("flagged");
  const modal = $("viewer"), pics = $("pictures"), language = $("language");
  const secondLook=$("second-look");
  const baseLanguage=language.getAttribute("href");
  const repo = "https://github.com/AlexanderR1991/VENUS/blob/main/";
  const initial = new URLSearchParams(location.search);
  const words = s => s.toLocaleLowerCase(lang).normalize("NFD").replace(/[\u0300-\u036f]/g,"");
  const types = {
    visual:t("Sichtprüfung","Visual review"), finding:t("Befund","Finding"),
    radar:t("Gesamtaufnahme","Whole scene"), direction:t("Richtungen","Directions"),
    pyramid:t("Pyramidenform","Pyramid shape"), pair:t("Querlinien","Crossbars"), cross:t("Kreuzung","Crossing")
  };
  const kind = k => types[k.split(":")[0]];
  async function get(file) {
    const res=await fetch("media/radar/"+file+".json",{cache:"no-cache"});
    if(!res.ok) throw Error(file);
    return res.json();
  }
  try {
    const [gallery, priorities, progress]=await Promise.all([get("gallery"),get("priorities"),get("scan-progress")]);
    const {rows,batches,scale}=gallery, records=priorities.records;
    // The existing gallery and grades also work without the extra echo report.
    let reading, locations;
    try{
      const [module,doc]=await Promise.all([import("./radar-reading.mjs"),get("reading")]);
      reading=module.reader(doc,{t,el,side,lang,repo});
      locations=doc.rows;
      order.add(new Option(t("Radarkontext","Radar context"),"echo"));
    }catch(error){console.warn("Radar context unavailable",error)}
    const source = new Map(batches.map(b=>[b.job,b.source]));
    const palette = new Map(scale.map(g=>[g.key,g]));
    const peers = new Map(rows.map(r=>[r.window+"/"+r.side,r]));
    const newest = new Set(batches.filter(b=>b.job!=="legacy").slice(0,2).map(b=>b.job));
    const specialLabel=t("Besonderheiten","Curiosities");
    const special=r=>specials.get(r.id)?.[lang];
    const grade = r => palette.get(r.grade||"gray");
    const rank = r => scale.indexOf(grade(r));
    if(gallery.schema!=="venus-browse-v1" || rows.length!==progress.visual.views ||
       rows.filter(r=>r.detail).length!==progress.visual.alerts ||
       rows.some(r=>r.keys.some(k=>records[k]?.window!==r.window) ||
         (r.grade&&records[r.keys[0]]?.grade!==r.grade))) throw Error("Inconsistent gallery");
    $("total-views").textContent=fmt(rows.length);
    $("total-alerts").textContent=fmt(progress.visual.alerts);
    $("total-cells").textContent=fmt(progress.visual.windows);
    $("totals").hidden=false;
    const label = r => r.grade ? grade(r)[lang]+" · "+grade(r)["title_"+lang] :
      t("Grau · Vergleichsbild","Grey · Comparison image");
    const sentence = text => text.split(/(?<=[.!?])\s+(?=[A-ZÄÖÜ])/u)[0];
    const overview = r => {
      const first=records[r.keys[0]];
      if(r.detail) {
        const point = records["visual:"+r.id.slice(0,8)];
        if(point.automaticGrade) return point.reason[lang];
        if(!de) return point.geo.en;
        const observation = sentence(r.note);
        if(point.grade==="white") return observation+" "+point.reason.de;
        return point.geo.de.startsWith(observation) ? point.geo.de : observation+" "+sentence(point.geo.de);
      }
      if(!first || r.grade==="gray") return de ? sentence(r.note) : first?.reason.en ||
        "This look has no separate alert. The opposite look can be inspected in the same window.";
      return first.reason[lang];
    };
    const alt = r => title(r)+" · "+side(r);
    const tag = r => {
      const n=el("span","badge",label(r));
      n.style.setProperty("--tone",grade(r).hex);
      return n;
    };
    function photo(r, large=false) {
      const frame=el("span","photo"), image=el("img");
      image.alt=alt(r);
      [image.height, image.width] = r.shape;
      image.loading=large?"eager":"lazy";
      image.decoding="async";
      image.onerror=()=>frame.replaceChildren(el("span","unavailable",t("Vorschau fehlt","Preview unavailable")));
      frame.append(image,scaleBar(r.shape[1]*cellKm));
      orientation(frame,r);
      if(r.point) {
        const mark=el("span","ring");
        mark.style.left=(r.point[0]/10)+"%";
        mark.style.top=(r.point[1]/10)+"%";
        mark.setAttribute("aria-hidden","true");
        frame.append(mark);
      }
      if(special(r)) frame.classList.add("special-photo");
      image.src=r.image;
      return frame;
    }
    const cards=new Map(), buttons=new Map();
    function card(r){
      if(cards.has(r.id)) return cards.get(r.id);
      const li=el("li","row"), open=el("button","open-view");
      li.dataset.id=r.id;
      li.dataset.grade=grade(r).key;
      li.dataset.run=r.job;
      const copy=el("span","copy");
      const meta=[jobName(r.job),r.name?r.window:null,side(r)].filter(Boolean);
      if(r.detail) meta.push(t("Sichthinweis","Visual alert"));
      if(r.second) meta.push(t("Zweitsicht","Second reading"));
      const feature=special(r);
      copy.append(el("span","meta",meta.join(" · ")),
        el("span","heading",feature ? feature.title+" · "+title(r) : title(r)),
        el("span","reason",feature?.question || overview(r)));
      const context=reading?.label(r);
      if(context) copy.append(el("span","echo-label",context));
      open.type="button";
      open.append(photo(r),copy);
      open.addEventListener("click",()=>inspect(r));
      const links=el("div","row-links");
      if(feature) links.append(el("span","special-badge",specialLabel));
      links.append(tag(r));
      if(r.atlas) {
        const a=el("a","atlas-link",r.keys.length ? t("Im Atlas öffnen →","Open in atlas →") :
          t("Gebiet im Atlas →","Area in atlas →"));
        a.href=atlas(r.atlas);
        links.append(a);
      }
      li.append(open,links);
      cards.set(r.id,li);
      return li;
    }
    let patch=initial.get("patch"), test=initial.get("test"), patchLink;
    function selectPatch(key,group,link){
      patch=key;
      test=group;
      patchLink=link;
      sync(modal.open ? visible[position]?.id : null);
    }
    let place=/^(?:[1-9]|10)$/.test(initial.get("jpl")) ? Number(initial.get("jpl")) : 0;
    const comparison=import("./jpl-comparison.mjs?v=scale1").then(module=>{
      module.mount($("network"),t,{series:true,initial:place,onChange:value=>{
        place=value;
        sync(modal.open ? visible[position]?.id : null);
      }});
      return module.mount($("image-label"),t);
    }).catch(error=>console.warn("JPL comparison unavailable",error));
    let terrain, network=initial.get("net")==="1";
    $("frame").dataset.network=network?"1":"0";
    $("frame").addEventListener("networkchange",e=>{
      network=e.detail;
      $("frame").dataset.network=network?"1":"0";
      if(network) terrain?.original();
      sync(modal.open ? visible[position]?.id : null);
    });
    function sync(id){
      const params=new URLSearchParams();
      if(query.value.trim()) params.set("q",query.value.trim());
      if(run.value!=="all") params.set("run",run.value);
      if(order.value!=="new") params.set("sort",order.value);
      if(flagged.checked) params.set("alerts","1");
      if(filter==="special") params.set("category","special");
      else if(filter!=="all") params.set("colour",filter);
      if(secondLook.open && patch){
        params.set("patch",patch);
        if(test) params.set("test",test);
        if(patchLink) patchLink.href="?"+params.toString()+"#second-look";
      }
      if(place) params.set("jpl",place);
      if(id) params.set("image",id);
      if(id && network) params.set("net","1");
      const suffix=(params.size?"?"+params.toString():"")+(secondLook.open?"#second-look":"");
      history.replaceState(null,"",location.pathname+suffix);
      language.href=baseLanguage+suffix;
    }
    for(const b of batches) run.add(new Option(jobName(b.job)+" · "+fmt(b.views),b.job));
    run.options[1].disabled=!newest.size;
    if(source.has(initial.get("run"))||initial.get("run")==="latest") run.value=initial.get("run");
    const sort=initial.get("sort");
    if(sort==="rank" || sort==="rank-reverse" || (reading && sort==="echo")) order.value=sort;
    query.value=(initial.get("q")||"").slice(0,96);
    flagged.checked=initial.get("alerts")==="1";
    let filter=initial.get("category")==="special" ? "special" :
      palette.has(initial.get("colour")) ? initial.get("colour") : "all";
    const intro=el("section","special-intro");
    intro.append(el("h2","special-badge",specialLabel),el("p","",t(
      "Manchmal sehen wir in einer Landschaft etwas Vertrautes. Was erkennst du auf den ersten Blick? Öffne ein Bild und vergleiche deinen Eindruck mit den Radardaten.",
      "Sometimes a landscape reminds us of something familiar. What do you see at first glance? Open an image to compare your impression with the radar evidence.")));
    $("result-head").before(intro);
    let visible=[], position=-1;
    for(const g of [{key:"all",de:"Alle",en:"All"},...scale,{key:"special",[lang]:specialLabel}]){
      const button=el("button","colour");
      button.type="button";
      button.dataset.key=g.key;
      if(g.hex) button.style.setProperty("--tone",g.hex);
      if(g["title_"+lang]) button.title=g["title_"+lang];
      button.append(el("span","",g[lang]),el("b"));
      button.addEventListener("click",()=>{filter=filter===g.key?"all":g.key;render(true)});
      buttons.set(g.key,button);
      $("colours").append(button);
    }
    const searchIndex = new Map(rows.map(r=>[r.id,words([r.window, r.name?.de,r.name?.en, r.id,r.job,
        special(r) && [specialLabel,special(r).title,special(r).question].join(" "),
        side(r),r.note,r.second?.note,r.second?.assessment,label(r),...r.keys.map(kind),...r.keys.map(k=>records[k].geo[lang]),
        ...r.keys.filter(k=>records[k].automaticGrade).map(k=>records[k].reason[lang])].join(" "))]));
    function render(scroll=false){
      const tokens=words(query.value.trim()).split(/\s+/);
      const pool=rows.filter(r=>(run.value==="all"||(run.value==="latest"?newest.has(r.job):r.job===run.value)) &&
        (!flagged.checked||r.detail) && tokens.every(term=>searchIndex.get(r.id).includes(term)));
      for(const [key,button] of buttons){
        const n=key==="all"?pool.length:pool.filter(r=>key==="special"?special(r):grade(r).key===key).length;
        button.querySelector("b").textContent=fmt(n);
        button.setAttribute("aria-pressed",filter===key);
      }
      intro.hidden=filter!=="special";
      visible=pool.filter(r=>filter==="special" ? special(r) : filter==="all" || grade(r).key===filter);
      // Sort groups only, retaining the newest runs first within each colour.
      if(order.value==="rank") visible.sort((a,b)=>rank(a)-rank(b));
      else if(order.value==="rank-reverse") visible.sort((a,b)=>rank(b)-rank(a));
      else if(order.value==="echo" && reading) visible.sort((a,b)=>reading.rank(a)-reading.rank(b));
      pics.dataset.order=order.value;
      const summary=fmt(visible.length)+t(" von "," of ")+fmt(rows.length)+t(" Aufnahmen"," images");
      const recent=run.value==="latest" ? " · "+[...newest].join(" / ") : "";
      $("result-count").textContent=summary+recent;
      $("empty").hidden=!!visible.length;
      pics.replaceChildren(...visible.map(card));
      sync();
      if(scroll&&$("filters").getBoundingClientRect().top<=1) $("filters").scrollIntoView();
    }
    function svgNode(name,attrs){
      const n=document.createElementNS("http://www.w3.org/2000/svg",name);
      for(const [k,v] of Object.entries(attrs)) n.setAttribute(k,v);
      return n;
    }
    function distance(r,pick,[x,y],[u,v]){
      const [width,height]=pick.previewSize, [rows,cols]=r.shape;
      const km=cellKm*Math.hypot((u-x)*cols/width,(v-y)*rows/height);
      return "≈ "+km.toFixed(1).replace(".",t(",","."))+" km";
    }
    // A user-selected span in the full preview. The dots are picks, not detected corners.
    function measuredSpan(r,pick){
      const frame=photo(r,true), [width,height]=pick.previewSize;
      const [a,b]=pick.previewEndpoints, [x1,y1]=a, [x2,y2]=b;
      const svg=svgNode("svg",{viewBox:[-.5,-.5,width,height].join(" "),class:"distance-line","aria-hidden":"true"});
      for(const [stroke,size] of [["#021222",3.3],["#94daff",1.7]]){
        svg.append(svgNode("line",{x1,y1,x2,y2,stroke,"stroke-width":size,"stroke-dasharray":"5 3"}));
      }
      for(const [cx,cy] of [a,b]){
        svg.append(svgNode("circle",{cx,cy,r:3.1,fill:"#9bdcff",stroke:"#001725","stroke-width":1.4}));
      }
      const label=el("span","distance-label",distance(r,pick,a,b));
      label.style.left=100*((x1+x2+1)/2/width+0.045)+"%";
      label.style.top=100*(y1+y2+1)/2/height+"%";
      frame.append(svg,label);
      return frame;
    }
    // This quadrilateral was picked on the full browse image. The 1:1 pair cuts off its west side.
    function measuredField(r, pick){
      const [width]=pick.previewSize, [,cols]=r.shape;
      const p=pick.previewCorners, crop=el("div","metric-crop"), img=el("img");
      const [left,top,w,h]=[16,36,164,94];
      img.alt=alt(r);
      img.src=r.image;
      Object.assign(img.style,{left:(-100*left/w)+"%",top:(-100*top/h)+"%",width:(100*width/w)+"%"});
      crop.style.aspectRatio=w+" / "+h;
      const node=svgNode;
      // The coordinate origin of the stored picks is the centre of pixel (0, 0).
      const svg=node("svg",{viewBox:[left-.5,top-.5,w,h].join(" "),role:"img"});
      const outline=p.map(xy=>xy.join(",")).join(" ");
      for(const [stroke,size] of [["#031120",1.25],["#78ceff",.7]]){
        svg.append(node("polygon",{points:outline,fill:"none",stroke,"stroke-width":size,"stroke-dasharray":"2 1.4"}));
      }
      const offsets=[[0,-19],[26,0],[0,20],[-26,0]];
      const labels=p.map(([x,y],i)=>{
        const [u,v]=p[(i+1)%4], [dx,dy]=offsets[i];
        const label=distance(r,pick,[x,y],[u,v]);
        const group=node("g",{transform:"translate("+((x+u)/2)+" "+((y+v)/2)+")"});
        const box=node("g",{transform:"translate("+dx+" "+dy+")"});
        const text=node("text",{y:2.1,fill:"#e0f5ff","text-anchor":"middle"});
        text.textContent=label;
        box.append(node("rect",{x:-19,y:-5.5,width:38,height:11,rx:2,fill:"#081b2d",stroke:"#7ed0ff","stroke-width":.42}),text);
        group.append(node("line",{x2:dx,y2:dy,stroke:"#83d6ff","stroke-width":.55}),box);
        svg.append(group,node("circle",{cx:x,cy:y,r:1.15,fill:"#92ddff",stroke:"#001727","stroke-width":.55}));
        return label;
      });
      svg.setAttribute("aria-label",t("Von oben im Uhrzeigersinn · ","Clockwise from the top · ")+labels.join(" · "));
      crop.append(img,svg,scaleBar(w/width*cols*cellKm));
      orientation(crop,r);
      return crop;
    }
    const key=el("div","gyro-key"), gyroToggle=el("button","",t("Orientierung","Orientation"));
    const gyroCaption=el("span");
    gyroToggle.id="gyro-toggle";
    gyroToggle.type="button";
    gyroToggle.setAttribute("aria-controls","frame");
    gyroToggle.setAttribute("aria-pressed","true");
    key.append(gyroToggle,gyroCaption);
    $("switch-image").after(key);
    gyroToggle.onclick=()=>{
      const hidden=modal.classList.toggle("gyro-off");
      gyroToggle.setAttribute("aria-pressed",String(!hidden));
    };
    function inspect(r){
      if(!r) return;
      position=visible.indexOf(r);

      $("position").textContent=fmt(position+1)+" / "+fmt(visible.length);
      $("prev").disabled=position===0;
      $("next").disabled=position===visible.length-1;
      const opposite=peers.get(r.window+"/"+(r.side==="Left"?"Right":"Left"));
      const controls=$("switch-image"), frame=$("frame"), explanation=$("explanation");
      const [lat,lon]=r.centre;
      const coords=Math.abs(lat).toFixed(2)+"° "+(lat<0?"S":"N")+" · "+lon.toFixed(2)+"° "+t("O","E");
      const options=[[t("Übersicht","Overview"),r]];
      if(opposite) options.push([t("Gegenblick","Opposite look"),opposite]);
      if(r.detail) options.push([opposite ? t("Detailpaar","Detail pair") : t("Ausschnitt","Close-up"),null]);
      const pick=records["visual:"+r.id.slice(0,8)]?.targeted;
      const measure=["quadrilateral","diagonal"].includes(pick?.subject) && pick.sha256.startsWith(r.id);
      terrain?.begin(r,network,locations?.[r.id]?.point);
      if(measure) options.push([t("Maße","Lengths"),null]);
      controls.replaceChildren();
      function describe(r){
        $("picture-title").textContent=alt(r);
        const note=el("p","original",r.note);
        note.lang="de";
        explanation.replaceChildren();
        const feature=special(r);
        if(feature){
          const box=el("section","special-note");
          const link=el("a","special-badge",specialLabel);
          link.href="?category=special";
          box.append(link,el("h3","",feature.title),el("p","question",feature.question),el("p","",feature.context));
          explanation.append(box);
        }
        explanation.append(tag(r));
        if(!de) explanation.append(el("p","meta","Original observation · German"));
        explanation.append(note);
        const panel=reading?.panel(r,peers.get(r.window+"/"+(r.side==="Left"?"Right":"Left")),order.value==="echo");
        if(panel) explanation.append(panel);
        if(r.second){
          const extra=el("details","second"), more=r.second;
          const link=el("a","atlas-link",t("Zweitprotokoll ↗","Second report ↗"));
          link.href=repo+more.source;
          const heading=more.point ? t("Zweitsicht mit Hinweis","Second reading with a flag") :
            t("Zweitsicht ohne Hinweis","Second reading without a flag");
          extra.append(el("summary","",heading),el("p","meta",
            t("Gleiche Aufnahme · keine zusätzliche Wertung","Same image · no additional grade · notes in German")));
          if(more.point){
            const inset=photo({...r,point:more.point},true);
            inset.querySelector(".ring").classList.add("secondary");
            extra.append(inset);
          }
          for(const text of [more.note,more.assessment].filter(Boolean)){
            const paragraph=el("p","",text);
            paragraph.lang="de";
            extra.append(paragraph);
          }
          extra.append(link);
          explanation.append(extra);
        }
        const lab=el("a","atlas-link lab-link",t("Im 3D-Radarlabor öffnen →","Open in 3D radar lab →"));
        lab.href="radar-lab.html?lang="+lang+"&image="+r.id;
        const cut=el("a","atlas-link",t("Gelände im Querschnitt →","Terrain cross section →"));
        cut.href="radar-lab.html?lang="+lang+"&section=1&image="+r.id+"#section";
        explanation.append(lab,cut);
        if(!r.keys.length){
          explanation.append(el("p","",t("Für diese Blickrichtung liegt kein eigener Prüfpunkt vor.","There is no separate marker for this look.")));
        }
        const related=$("related");
        related.replaceChildren();
        for(const [j,key] of r.keys.entries()){
          const item=records[key], group=el("details"), summary=el("summary");
          const g=palette.get(item.grade);
          const text=kind(key)+(key.startsWith("direction:")?" "+key.split("-").pop():"");
          summary.append(el("span","",text),el("span","badge",g[lang]));
          summary.style.setProperty("--tone",g.hex);
          group.open=j===0;
          const link=el("a","atlas-link",t("Im Atlas öffnen →","Open in atlas →"));
          link.href=atlas(key);
          group.append(summary,el("p","",item.reason[lang]),el("p","",item.geo[lang]),link);
          related.append(group);
        }
        if(!r.keys.length && r.atlas){
          const a=el("a","atlas-link",t("Gebiet im Atlas →","Area in atlas →"));
          a.href=atlas(r.atlas);
          related.append(a);
        }
        comparison.then(show=>show?.({lat:r.centre[0],lon:r.centre[1],window:r.window,side:r.side}));
        $("log").href=repo+source.get(r.job);
      }
      function mode(i){
        const chosen=options[i][1];
        describe(chosen||r);
        const target=chosen && records["visual:"+chosen.id.slice(0,8)]?.targeted;
        terrain?.show(chosen,chosen && target?.sha256?.startsWith(chosen.id) ? target : null,
                      chosen && special(chosen),()=>mode(0));
        const paired=!chosen && opposite && !(measure && i===options.length-1);
        const fromWest=(chosen||r).side==="Left";
        gyroCaption.textContent=t("Der weiße Punkt zeigt den Bildort, Gold den Äquator. ","The white dot marks the site, the gold line the equator. ")+
          (paired ? t("Die Pfeile zeigen die ungefähren Radarrichtungen.","Arrows show approximate radar directions.") :
           fromWest ? t("Radar etwa von West nach Ost →","Radar roughly west to east →") :
                      t("Radar etwa von Ost nach West ←","Radar roughly east to west ←"));
        for(const [j,button] of [...controls.children].entries()) button.setAttribute("aria-pressed",j===i);
        if(measure && i===options.length-1){
          if(pick.subject==="diagonal"){
            frame.replaceChildren(measuredSpan(r,pick));
            $("image-label").textContent=alt(r)+" · "+coords+" · "+t(
              "Die gestrichelte Strecke verbindet zwei gewählte Punkte. Eine durchgehende Kante ist ungewiss.",
              "The dashed line joins two selected points. A continuous edge is uncertain.");
            return;
          }
          frame.replaceChildren(measuredField(r,pick));
          $("image-label").textContent=t(
            "Oben links · Geschätzte Luftlinien zwischen vier gewählten Punkten. Die Ecke unten links ist unscharf. Kein Gegenblick.",
            "Upper left · Estimated straight-line distances between four selected points. The lower left corner is unclear. No opposite look.");
        }else if(chosen){
          frame.replaceChildren(photo(chosen,true));
          $("image-label").textContent=[chosen.window,side(chosen),coords,opposite?null:t("Kein Gegenblick","No opposite look")].filter(Boolean).join(" · ");
        }else{
          const zoom=el("img");
          zoom.alt=opposite ? t("Dieselbe Stelle in beiden Blickrichtungen","The same position in both looks") :
            t("Ausschnitt links, rechts fehlen die Daten","Detail on the left, missing data on the right");
          const pair=el("div","detail-pair");
          zoom.onerror=()=>pair.replaceChildren(el("span","unavailable",t("Vorschau fehlt","Preview unavailable")));
          zoom.src=r.detail;
          pair.append(zoom);
          detailScales(pair,r);
          frame.replaceChildren(pair);
          $("image-label").textContent=side(r)+" / "+(opposite ?
            t("Gegenblick · Schwarz zeigt Datenlücken","Opposite look · Black marks data gaps") :
            t("Kein Gegenblick · Rechts fehlen die Daten","No opposite look · Data missing on the right"));
        }
      }
      options.forEach(([text],i)=>{
        const btn=el("button","mode",text);
        btn.onclick=()=>mode(i);
        controls.append(btn);
      });
      controls.hidden=options.length<2;
      mode(measure && !terrain && !network ? options.length-1 : 0);
      sync(r.id);
      if(!modal.open) modal.showModal();
      $("viewer-body").scrollTop=0;
    }
    $("prev").onclick=()=>inspect(visible[position-1]);
    $("next").onclick=()=>inspect(visible[position+1]);
    $("close").onclick=()=>modal.close();
    modal.addEventListener("keydown",event=>{
      if(event.target.matches("select") || !["ArrowLeft","ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      inspect(visible[position+(event.key==="ArrowLeft"?-1:1)]);
    });
    modal.addEventListener("close",()=>{
      terrain?.close();
      sync();
      cards.get(visible[position]?.id)?.querySelector("button")?.focus({preventScroll:true});
      cards.get(visible[position]?.id)?.scrollIntoView({block:"nearest"});
    });
    $("reset").onclick=()=>{
      query.value="";run.value="all";order.value="new";flagged.checked=false;filter="all";render(true);
      query.focus();
    };
    $("filters").onsubmit=e=>e.preventDefault();
    query.addEventListener("input",()=>render(true));
    for(const input of [run,flagged,order]) input.addEventListener("change",()=>render(true));
    // A missing second pass must never take down the original gallery.
    let loaded=false;
    async function openReview(){
      if(!secondLook.open || loaded) return;
      loaded=true;
      try{
        const [module, data]=await Promise.all([import("./second-look.js?v=gyro1"),get("second-look")]);
        module.mount(data,{t,el,fmt,side,peers,atlas,rows,patch,test,selectPatch,body:$("look-body")});
      }catch{
        loaded=false;
        $("look-body").textContent=t("Messungen nicht verfügbar. Zum erneuten Laden schließen und öffnen.",
          "Measurements unavailable. Close and reopen to retry.");
      }
    }
    secondLook.ontoggle=()=>{
      sync(modal.open ? visible[position]?.id : null);
      openReview();
    };
    secondLook.hidden=false;
    const jump=!!patch || location.hash==="#second-look";
    if(jump) secondLook.open=true;
    openReview();
    render();
    $("filters").hidden=$("result-head").hidden=false;
    $("state").hidden=true;
    if(jump) secondLook.scrollIntoView();
    try{
      const {catalogTerrain}=await import("./catalog-terrain.mjs");
      terrain=catalogTerrain(modal,{el,t});
      if(modal.open) inspect(visible[position]);
    }catch(error){console.warn("3D controls unavailable",error)}
    if(initial.has("image") && !modal.open)inspect(visible.find(r=>r.id===initial.get("image")));
  } catch(error) {
    console.error(error);
    secondLook.hidden=true;
    const retry=el("button","guide-button",t("Neu laden","Reload"));
    retry.onclick=()=>location.reload();
    $("state").hidden=false;
    $("state").replaceChildren(t("Die Bildliste konnte nicht vollständig geladen werden. ","The image list could not be loaded in full. "),retry);
  }
})();
