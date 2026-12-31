/* Each review has its own priority, even when several share one radar window. */
function planetAtlas(records,priorities,lang,onSelect,legacyScale){
  "use strict";
  const t=(a,b)=>lang==="de"?a:b;
  const names={
    radar:["Radarbilder","Radar images"],cross:["Kreuzungen","Crossings"],pair:["Querlinien","Crossbars"],
    finding:["Wichtige Befunde","Key findings"],pyramid:["Pyramidensuche","Pyramid search"],direction:["Richtungsfelder","Direction tests"],
    coast:["Küstenvergleich","Coast survey"],water:["Modellküsten","Model shores"],
    visual:["Sichtprüfung","Visual review"],archive:["Frühere Messreihen","Earlier surveys"]
  };
  const labels=Object.fromEntries(Object.entries(names).map(([k,pair])=>[k,t(...pair)]));
  const basics=["radar","cross","pair","finding"];
  const colours=new Set(),types=new Set(),muted=new Set();
  const search=$("atlas-search"),list=$("atlas-results"),pane=$("projection"),near=$("nearby-pick");
  const normalize=s=>s.toLocaleLowerCase(lang).normalize("NFD").replace(/[\u0300-\u036f]/g,"");
  const byKey=new Map(),rows=new Map(),checkboxes=new Map();
  const scale=Array.isArray(priorities?.scale)?priorities.scale:[];
  // Shared links encode hidden points by position in the original colour order.
  // Keep that order for the bit mask only, independent of revised priorities.
  const legacyRank=r=>r.grade?legacyScale.findIndex(g=>g.key===r.grade):legacyScale.length;
  const linkOrder=[...records].sort((a,b)=>legacyRank(a)-legacyRank(b));
  const showPriority=planetPriorityPanel(lang);
  let missingPriorities=false;
  let active=null,visible=[],matches=[],groupKey="";
  function el(tag,cls,text){
    const node=document.createElement(tag);
    if(cls)node.className=cls;
    if(text)node.textContent=text;
    return node;
  }
  for(const record of records){
    const {id,kind}=record;
    record.key=kind+":"+id;
    if(byKey.has(record.key)||!labels[kind])throw Error("Invalid atlas record "+record.key);
    const measured=!["water","coast","archive"].includes(kind);
    const entry=measured&&priorities?.records?.[record.key];
    if(entry?.evidence&&["reason","geo","test"].every(k=>typeof entry[k]?.[lang]==="string")){
      record.rating=scale.find(g=>g.key===entry.grade);
      if(record.rating)record.priority=entry;
    }
    record.grade=record.rating?.key;
    if(measured&&!record.priority)missingPriorities=true;
    byKey.set(record.key,record);
    record.name=record.name||record["name_"+lang];
    record.search=normalize([id,record.key,record.name,record.name_de,record.name_en,...names[kind],
      record.keywords,record.aliases,record.field,record.rating?.de,record.rating?.en,
      record.rating?.title_de,record.rating?.title_en,record.rightImage&&"Gegenblick Opposite look"].join(" "));
  }
  search.maxLength=128;
  const rank=r=>r.rating?scale.indexOf(r.rating):scale.length;
  records.sort((a,b)=>rank(a)-rank(b));
  const buttons=scale.map(g=>{
    const button=el("button");
    button.dataset.grade=g.key;
    button.style.setProperty("--dot",g.hex);
    button.title=g["title_"+lang];
    button.append(el("span","",g[lang]),el("b"));
    button.onclick=()=>{
      if(colours.has(g.key))colours.delete(g.key);else colours.add(g.key);
      filter();
    };
    $("grade-filters").append(button);
    return button;
  });
  for(const [kind,name] of Object.entries(labels)){
    const group=records.filter(r=>r.kind===kind),total=group.length;
    if(!total)continue;
    group.forEach((r,i)=>{if(r.numberedLabel)r.label=r.numberedLabel(i+1)});
    const label=el("label"),box=el("input");
    box.type="checkbox";box.value=kind;
    box.onchange=()=>{
      if(box.checked)types.add(kind);else types.delete(kind);
      filter();
    };
    checkboxes.set(kind,box);
    label.append(box,name,el("span","",String(total)));
    if(kind==="pyramid")$("series").prepend(label);
    else $(basics.includes(kind)?"series":"extras").append(label);
  }
  function resultRow(r){
    if(rows.has(r))return rows.get(r);
    const row=el("div","atlas-result"),button=el("button"),box=el("input");
    row.dataset.key=r.key;
    row.style.setProperty("--dot",r.rating?.hex||"var(--aqua)");
    if(r.grade)row.dataset.grade=r.grade;
    if(r.special)row.classList.add("special-result");
    const summary=[r.special,labels[r.kind],r.rating?.[lang]||r.id,r.verdict].filter(Boolean).join(" · ");
    button.append(el("span","",r.name),el("small","",summary));
    button.onclick=()=>{
      open(r.key);
      if($("filters")?.open)$("filters").close();
      else if(mobile.matches){
        $("layers").open=false;
        $("globe-view").focus({preventScroll:true});
        $("projection").scrollIntoView({block:"center"});
      }
    };
    box.type="checkbox";
    box.setAttribute("aria-label",t("Auf Karte zeigen","Show on map")+" · "+r.name+" · "+labels[r.kind]);
    box.onchange=()=>{
      if(box.checked)muted.delete(r);else muted.add(r);
      filter();
    };
    row.append(button,box);
    rows.set(r,row);
    return row;
  }
  function select(r,centre=true,write=true){
    if(active)resultRow(active).firstChild.removeAttribute("aria-current");
    active=r||null;
    $("no-results").hidden=!!active;
    $("selection").hidden=$("jump-to-record").hidden=!active;
    $("previous").disabled=$("next").disabled=visible.length<2;
    if(active){
      const row=resultRow(r);
      row.firstChild.setAttribute("aria-current","true");
      if(list.clientHeight&&centre){
        const y=row.offsetTop;
        if(y<list.scrollTop||y+row.offsetHeight>list.scrollTop+list.clientHeight)list.scrollTop=y;
      }
      $("selection").dataset.key=r.key;
      $("record-type").textContent=r.label||labels[r.kind]+" / "+r.id;
      $("jump-to-record").textContent=r.name+" ↓";
      $("jump-to-record").style.color=r.rating?.hex||"var(--aqua)";
      $("jump-to-record").onclick=()=>{
        $("selection").scrollIntoView({block:"start"});
        $("record-name").focus({preventScroll:true});
      };
      $("record-name").textContent=r.headline||r.name;
      const grade=$("record-grade");
      grade.style.setProperty("--dot",r.rating?.hex||"var(--aqua)");
      if(r.grade)grade.dataset.grade=r.grade;
      else delete grade.dataset.grade;
      grade.textContent=r.rating?t("Prüfpriorität","Review priority")+" · "+r.rating[lang]+" · "+r.rating["title_"+lang]:
        r.verdict||t("Ohne Farbwertung","Unrated");
      const degrees=x=>Math.abs(x).toLocaleString(lang,{maximumFractionDigits:5})+"°";
      $("record-position").textContent=degrees(r.lat)+(r.lat<0?" S":" N")+" · "+degrees(r.lon)+t(" O"," E");
    }else delete $("selection").dataset.key;
    onSelect(active,centre,write);
    showPriority(active?.priority,active?.verdict,active?.kind);
  }
  function filter(target,centre,write=true){
    const words=normalize(search.value.trim()).split(/\s+/);
    const subset=records.filter(r=>types.has(r.kind)&&words.every(w=>r.search.includes(w)));
    scale.forEach((g,i)=>{
      const b=buttons[i],count=subset.filter(r=>r.grade===g.key).length;
      b.lastChild.textContent=count;
      b.setAttribute("aria-pressed",colours.has(g.key));
      b.setAttribute("aria-label",g[lang]+" · "+g["title_"+lang]+" · "+count);
    });
    let extra=0;
    for(const [kind,box] of checkboxes){
      box.checked=types.has(kind);
      if(box.checked&&kind!=="pyramid"&&!basics.includes(kind))extra++;
    }
    $("extras-count").textContent=extra?"+"+extra:"";
    matches=subset.filter(r=>!r.rating||colours.has(r.grade));
    visible=matches.filter(r=>!muted.has(r));
    $("atlas-count").value=visible.length+" / "+matches.length;
    if($("shown"))$("shown").textContent=visible.length;
    $("atlas-count").title=t("Eingeblendet / gefiltert","Shown / matching");
    $("show-all").disabled=matches.length===visible.length;
    $("hide-all").disabled=!visible.length;
    const focus=list.contains(document.activeElement)?document.activeElement:null;
    const scroll=list.scrollTop;
    list.replaceChildren(...matches.map(r=>{
      const row=resultRow(r);
      row.lastChild.checked=!muted.has(r);
      return row;
    }));
    const extend=$("extend-search");
    const other=search.value.trim()?records.filter(r=>!types.has(r.kind)&&words.every(w=>r.search.includes(w))):[];
    extend.hidden=!other.length;
    if(other.length){
      extend.textContent=t("Auch in ausgeblendeten Ebenen suchen","Search hidden layers too")+" (+"+other.length+")";
      extend.onclick=()=>{other.forEach(r=>types.add(r.kind));filter()};
    }
    if(!matches.length&&!other.length)list.append(el("p","quiet",t("Keine passenden Orte.","No matching locations.")));
    list.scrollTop=scroll;
    if(focus?.isConnected)focus.focus({preventScroll:true});
    const next=target||(visible.includes(active)?active:visible[0]);
    select(next,centre??(next!==active),write);
  }
  function open(key,centre=true,write=true){
    const r=byKey.get(key);
    if(!r)return false;
    if(visible.includes(r)){select(r,centre,write);return true}
    // Enable only what a direct link needs. Preserve unrelated filters.
    if(!normalize(search.value.trim()).split(/\s+/).every(w=>r.search.includes(w)))search.value="";
    types.add(r.kind);
    if(r.grade)colours.add(r.grade);
    muted.delete(r);
    filter(r,centre,write);
    return true;
  }
  function reset(){
    types.clear();basics.forEach(k=>types.add(k));
    scale.forEach(g=>colours.add(g.key));
    search.value="";muted.clear();
  }
  reset();
  $("clear-filters").onclick=$("restore").onclick=()=>{reset();filter()};
  $("all-colours").onclick=()=>{scale.forEach(g=>colours.add(g.key));filter()};
  $("no-colours").onclick=()=>{colours.clear();filter()};
  $("show-all").onclick=()=>{matches.forEach(r=>muted.delete(r));filter()};
  $("hide-all").onclick=()=>{matches.forEach(r=>muted.add(r));filter()};
  search.oninput=()=>{
    const term=normalize(search.value.trim());
    if(term){
      const ids=records.filter(r=>normalize(r.id)===term||normalize(r.key)===term);
      const candidates=ids.length?ids:records.filter(r=>r.search.includes(term));
      if(!candidates.some(r=>types.has(r.kind)&&(!r.grade||colours.has(r.grade)))){
        for(const r of candidates){
          types.add(r.kind);
          if(r.grade)colours.add(r.grade);
        }
      }
      if(ids.length===1){muted.delete(ids[0]);filter(ids[0]);return}
    }
    filter();
  };
  function only(kind,key){
    reset();types.clear();types.add(kind);
    filter(byKey.get(key),true);
  }
  // Serialize only when a visitor asks for a link.
  function snapshot(p){
    p.set("layers",[...types].join(","));
    p.set("colours",[...colours].join(","));
    if(search.value)p.set("query",search.value);
    if(muted.size){
      const data=new Uint8Array(Math.ceil(records.length/8));
      linkOrder.forEach((r,i)=>{if(muted.has(r))data[i>>3]|=1<<(i%8)});
      p.set("hide",records.length+"."+btoa(String.fromCharCode(...data)));
    }
  }
  function restore(p,key){
    reset();
    if(p.has("layers")){
      types.clear();
      for(const k of p.get("layers").split(","))if(checkboxes.has(k))types.add(k);
    }
    if(p.has("colours")){
      colours.clear();
      for(const g of scale)if(p.get("colours").split(",").includes(g.key))colours.add(g.key);
    }
    search.value=(p.get("query")||"").slice(0,128);
    if(p.has("hide")){
      const [count,bits]=p.get("hide").split(".");
      if(Number(count)===records.length&&bits&&bits.length<=1000){
        try{
          const bytes=atob(bits);
          if(bytes.length===Math.ceil(records.length/8))
            linkOrder.forEach((r,i)=>{if(bytes.charCodeAt(i>>3)&(1<<(i%8)))muted.add(r)});
        }catch{/* Invalid link. The other filters still work. */}
      }
    }
    const r=byKey.get(key);
    if(r){
      types.add(r.kind);muted.delete(r);
      if(r.grade)colours.add(r.grade);
      if(!normalize(search.value.trim()).split(/\s+/).every(w=>r.search.includes(w)))search.value="";
    }
    filter(r,false,false);
  }
  for(const [id,delta] of [["previous",-1],["next",1]]){
    $(id).onclick=()=>select(visible[(visible.indexOf(active)+visible.length+delta)%visible.length]);
  }
  const narrow=matchMedia("(max-width: 1050px)");
  const mobile=matchMedia("(max-width: 740px)");
  function fit(){
    if($("filters")){
      $("open-filters").disabled=false;
      $("catalogue-list").open=$("layers").open=true;
      return;
    }
    $("catalogue-list").open=!narrow.matches;
    $("layers").open=!mobile.matches;
  }
  fit();
  mobile.addEventListener("change",fit);
  narrow.addEventListener("change",fit);
  $("catalogue").hidden=false;
  $("atlas-fallback").hidden=true;
  document.querySelector(".atlas-tools").hidden=false;

  // Anchor each group on a real position, prioritising the selected point.
  // Never mix far-side records into the near-side cluster.
  const markers=new Map();
  function projectPoints(project){
    const groups=[],width=pane.clientWidth,height=pane.clientHeight;
    function place(r){
      const xy=project(r);
      if(!xy)return;
      const x=xy[0]*width,y=xy[1]*height;
      const group=groups.find(g=>Math.hypot(x-g.x,y-g.y)<32);
      if(group)group.items.push(r);
      else groups.push({x,y,items:[r]});
    }
    if(active)place(active);
    for(const r of visible)if(r!==active)place(r);
    const current=new Set(groups.map(g=>g.items[0]));
    for(const [r,pin] of markers)if(!current.has(r)){pin.remove();markers.delete(r)}
    for(const {x,y,items} of groups){
      const r=items[0],n=items.length;
      let pin=markers.get(r);
      if(!pin){
        pin=el("button","atlas-pin");
        pin.dataset.key=r.key;
        if(r.special)pin.classList.add("special-pin");
        if(r.grade)pin.dataset.grade=r.grade;
        pin.style.setProperty("--dot",r.rating?.hex||"var(--aqua)");
        pin.onclick=()=>select(r);
        pane.append(pin);
        markers.set(r,pin);
      }
      pin.setAttribute("aria-pressed",r===active);
      pin.dataset.count=n;
      const hasFinding=items.some(item=>item.kind==="finding");
      pin.classList.toggle("has-finding",hasFinding);
      // The centre reflects the selected record, the rim the colours under it.
      const hues=[...new Set(items.map(item=>item.rating?.hex||"var(--aqua)"))];
      const ring=hues.map((hex,i)=>hex+" "+100*i/hues.length+"% "+100*(i+1)/hues.length+"%");
      pin.style.setProperty("--rim","conic-gradient("+ring.join(",")+")");
      pin.textContent=n>1?n:"";
      pin.title=[r.name,r.special,labels[r.kind],r.rating?.[lang],r.verdict,hasFinding&&r.kind!=="finding"&&labels.finding,n>1?t(n+" in der Gruppe",n+" in group"):""].filter(Boolean).join(" · ");
      pin.setAttribute("aria-label",pin.title);
      pin.style.left=x+"px";pin.style.top=y+"px";
    }
    const group=groups.find(g=>g.items[0]===active)?.items||[];
    $("nearby").hidden=group.length<2;
    const signature=group.map(r=>r.key).join("|");
    if(signature===groupKey)return;
    groupKey=signature;
    near.replaceChildren(...group.map(r=>new Option([r.name,labels[r.kind],r.rating?.[lang]].filter(Boolean).join(" · "),r.key)));
    $("nearby").firstElementChild.textContent=t("Gruppe","Group")+" · "+group.length;
  }
  near.onchange=()=>open(near.value);
  return {open,only,snapshot,restore,projectPoints,missingPriorities,has:key=>byKey.has(key),start:()=>filter(null,false,false)};
}
