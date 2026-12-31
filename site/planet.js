/* Orthographic globe / equirectangular map. Colours and illumination are illustrative. */
function waterView(z,width) {
  "use strict";
  const W=width||2048,H=W/2,rad=Math.PI/180,clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
  const missing=-32768;
  // Keep the 8K grid in 64 MiB. Shade only visible samples on this layer.
  function gradient(i){
    const x=i%W;
    const elevation=j=>z[j]===missing||z[j]===undefined?z[i]:z[j];
    const dx=elevation(i+(x===W-1?1-W:1))-elevation(i+(x===0?W-1:-1));
    const dy=elevation(i+W)-elevation(i-W);
    return clamp((dx*.8+dy*.6)*(W/2048)/1400,-.42,.43);
  }
  const light=W===2048?new Float32Array(W*H):null;
  if(light)for(let i=0;i<z.length;i++)light[i]=gradient(i);
  function ramp(stops){
    const map=new Uint8ClampedArray(16384*3);
    for(let i=0;i<16384;i++){
      const delta=i-4500;
      let j=0;
      while(j+2<stops.length&&delta>stops[j+1][0])j++;
      const a=stops[j],b=stops[j+1],f=clamp((delta-a[0])/(b[0]-a[0]),0,1);
      for(let k=0;k<3;k++)map[3*i+k]=a[k+1]+(b[k+1]-a[k+1])*f;
    }
    return map;
  }
  const sea=ramp([[-3000,6,17,45],[-1480,7,43,86],[-720,10,78,126],[-310,14,113,153],[-80,30,162,183],[-1,124,208,198],[0,241,211,154],[100,208,166,107],[350,153,119,78],[780,111,76,58],[1750,149,102,72],[3500,197,162,120],[8000,245,222,184]]);
  const ochre=ramp([[-2900,28,21,30],[-900,81,44,32],[50,125,65,41],[640,165,90,54],[1120,197,124,73],[2050,235,180,118],[4500,251,222,165],[9500,255,248,200]]);
  function render(bytes,w,h,lat,lon,level,style="globe",scale=1){
    const globe=style==="globe",regional=style==="local",dry=level===null;
    const lut=dry?ochre:sea;
    const c=Math.cos(lat*rad),s=Math.sin(lat*rad);
    for(let j=0;j<h;j++){
      const v=1-2*(j+.5)/h;
      const edge=globe?Math.sqrt(1-v*v):1;
      for(let i=Math.max(0,Math.floor((1-edge)*w/2));i<(1+edge)*w/2;i++){
        const u=(i+.5)*2/w-1,k=(j*w+i)*4;
        const r=globe?1-u*u-v*v:1;
        if(r<0)continue;
        const d=Math.sqrt(r);
        const a=globe?Math.asin(clamp(v*c+d*s,-1,1)):regional?lat*rad+v*scale/6051:Math.PI*v/2;
        const b=globe?lon*rad+Math.atan2(u,d*c-v*s):regional?lon*rad+u*scale*(w/h)/6051/c:Math.PI*u;
        const x=Math.floor(W*(1.5+b/(2*Math.PI)))%W,y=clamp(Math.floor(H*(.5-a/Math.PI)),0,H-1);
        const pos=y*W+x,el=z[pos];
        bytes[k+3]=255;
        if(el===missing){
          const grey=(((x+y)>>3)&1)?54:43;
          bytes[k]=grey;bytes[k+1]=grey+1;bytes[k+2]=grey+13;continue;
        }
        const dh=dry?el:el-level;
        const q=3*clamp(Math.floor(dh)+4500,0,16383);
        const ocean=!dry&&dh<0;
        const shade=1+(light?light[pos]:gradient(pos))*(ocean ? .19 : 1);
        let sun=1,rim=0,glint=0;
        if(globe){
          sun=.22+.95*Math.pow(Math.max(0,d*.8-u*.48+v*.34),.75);
          rim=Math.pow(1-d,4)*(.55+.45*sun);
          if(ocean)glint=46*Math.pow(Math.max(0,d*.946-u*.27+v*.174),38);
        }
        const intensity=sun*shade;
        bytes[k]=lut[q]*intensity+rim*65+glint;
        bytes[k+1]=lut[q+1]*intensity+rim*109+glint;
        bytes[k+2]=lut[q+2]*intensity+rim*143+glint;
      }
    }
  }
  return render;
}

// Decode the Magellan terrain once for the main globe and the timeline.
const venusTerrain=(async function(){
  const im=new Image();
  im.src="media/gtdr.png";
  await im.decode();
  if(im.naturalWidth!==2048||im.naturalHeight!==1024)throw Error("GTDR");
  const buffer=document.createElement("canvas");
  buffer.width=2048;buffer.height=1024;
  const c=buffer.getContext("2d");
  c.drawImage(im,0,0);
  const p=c.getImageData(0,0,2048,1024).data;
  const z=new Int16Array(2048*1024);
  for(let i=0;i<z.length;i++)z[i]=p[4*i+2]?p[4*i]*256+p[4*i+1]-4000:-32768;
  const model=buildWaterModel(z);
  const {sites,candidates}=model.select(model.flood(310).level);
  if(model.cells!==1923317||candidates!==21067||sites.length!==3)throw Error("GTDR calibration");
  return {z,model,sites,render:waterView(z),width:2048};
})();

(async function start(){
  const cx=$("ocean"),pane=$("projection"),slider=$("water-depth");
  const plots=[...document.querySelectorAll(".place")];
  const presets=[...document.querySelectorAll("[data-gel]")],t=(a,b)=>de?a:b;
  const normal=x=>((x+180)%360+360)%360-180, rad=Math.PI/180;
  const signed=x=>(Math.round(x)>0?"+":"")+Math.round(x)+" m";
  const fmt=new Intl.NumberFormat(de?"de-DE":"en-US",{minimumFractionDigits:1,maximumFractionDigits:1,style:"percent"});
  function toggle(e,v){e.setAttribute("aria-pressed",String(v))}
  try{
    const standardTerrain=await venusTerrain;
    const {z,sites}=standardTerrain;
    let terrain=standardTerrain,request={gel:0},byLevel=false;
    let lat=26,lon=14,flat=false,drag,frame,timer,atlas,current;
    let water=terrain.model.flood(0),waterEdited=false;
    const lang=de?"de":"en";
    const [scales,collection]=await Promise.all([
      import("./radar-scale.mjs?v=gyro1").catch(()=>null),import("./specials.mjs").catch(()=>null)
    ]);
    const survey=scanView(lang,()=>draw());
    const fingers=t("Ziehen oder Pfeiltasten zum Drehen","Drag or use arrow keys to rotate");
    function paint(canvas,w,h,a,b,style,scale=195){
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      const context=canvas.getContext("2d");
      const data=context.createImageData(w,h);
      terrain.render(data.data,w,h,a,b,water.level,style,scale);
      context.putImageData(data,0,0);
    }
    function draw(quick=false){
      const size=quick?320:terrain.width===8192?(flat?2400:1400):(flat?1200:800);
      paint(cx,size,flat?size/2:size,lat,lon,flat?"map":"globe");
      const c=Math.cos(lat*rad),s=Math.sin(lat*rad);
      pane.classList.toggle("flat",flat);
      toggle($("globe-view"),!flat);
      toggle($("flat-view"),flat);
      const hint=flat?t("Norden oben · 0° in der Mitte","North up · 0° at centre"):fingers;
      $("move").textContent=hint+(water.level===null?t(" · Höhenmodell mit Datenlücken"," · Elevation model with gaps"):t(" · Farben simuliert"," · Simulated colours"));
      cx.setAttribute("aria-label",flat?t("Weltkarte · Norden oben","Global map · north up"):fingers);
      function project(site){
        const a=site.lat*rad,d=(site.lon-lon)*rad,ca=Math.cos(a),sa=Math.sin(a);
        const x=flat?normal(site.lon)/180:ca*Math.sin(d);
        const y=flat?site.lat/90:sa*c-ca*s*Math.cos(d);
        if(!flat&&s*sa+c*ca*Math.cos(d)<0)return null;
        return [(1+x)/2,(1-y)/2];
      }
      atlas?.projectPoints(project);
      survey.draw(project,flat,current);
    }
    const book=document.body.classList.contains("book");
    let flight;
    function moveTo(site,animate){
      cancelAnimationFrame(flight);
      const a=lat,b=lon,da=site.lat-a,db=normal(site.lon-b);
      if(!book||!animate||flat||matchMedia("(prefers-reduced-motion: reduce)").matches||Math.hypot(da,db)<2){
        lat=site.lat;lon=normal(site.lon);draw();return;
      }
      const start=performance.now();
      function tick(now){
        const t=Math.max(0,Math.min(1,(now-start)/540));
        const u=t*t*(3-2*t);
        lat=a+da*u;lon=normal(b+db*u);
        draw(t<1);
        if(t<1)flight=requestAnimationFrame(tick);
      }
      flight=requestAnimationFrame(tick);
    }
    function queue(){
      cancelAnimationFrame(frame);clearTimeout(timer);
      frame=requestAnimationFrame(()=>draw(true));
      timer=setTimeout(()=>{cancelAnimationFrame(frame);draw()},140);
    }
    const chooseLayer=$("mode-layer"),chooseLevel=$("mode-level"),native=$("native-grid");
    const status=$("grid-status"),number=new Intl.NumberFormat(lang,{maximumFractionDigits:1});
    const meters=v=>v>0&&v<.05?t("<0,1 m","<0.1 m"):number.format(v)+" m";
    const percent=v=>v>0&&v<.0005?"<"+fmt.format(.001):
      v<1&&v>=.9995?">"+fmt.format(.999):fmt.format(v);
    function cellAt(point){
      const W=terrain.width,H=W/2;
      const x=Math.floor(W*(1.5+point.lon/360))%W;
      const y=Math.min(H-1,Math.max(0,Math.floor(H*(.5-point.lat/180))));
      return terrain.z[y*W+x];
    }
    function terrainHeight(){
      const node=$("local-height");
      node.hidden=!current;
      if(!current)return;
      const z0=cellAt(current);
      const reference=water.level===null?t("zur Referenzkugel","vs reference sphere"):t("zum Modellpegel","vs model waterline");
      const value=z0===-32768?t("Datenlücke","Data gap"):signed(z0-(water.level??0))+" "+reference;
      node.textContent=t("Rasterzelle der Auswahl · ","Selected grid cell · ")+value;
    }
    // A unit switch only moves the thumb. Keep the unrounded physical state
    // until the user actually edits a value, including across shared links.
    function syncWaterControls(){
      const m=terrain.model;
      const min=byLevel?m.min:0,max=byLevel?Math.floor(m.ceiling):11000;
      const label=byLevel?chooseLevel:chooseLayer;
      toggle(chooseLayer,!byLevel);toggle(chooseLevel,byLevel);
      slider.setAttribute("aria-label",label.querySelector("span").textContent);
      slider.min=min;slider.max=max;slider.step=byLevel?1:10;
      slider.value=byLevel?Math.round(water.level??min):Math.round(water.gel/10)*10;
      $("water-end").textContent=meters(max);
      $("water-end").setAttribute("aria-label",label.querySelector("span").textContent+" "+meters(max));
      $("water-start").textContent=byLevel?meters(min):"0 m";
      $("depth").value=meters(water.gel);
      $("waterline").value=water.level===null?"—":signed(water.level);
      const share=percent(water.wet);
      $("fraction").textContent=share;
      $("water-cover").textContent=share+t(" Meer"," sea");
      $("level").textContent=$("waterline").value;
      slider.setAttribute("aria-valuetext",(byLevel&&water.level!==null?signed(water.level):meters(water.gel))+
        " · "+$("water-cover").textContent);
      slider.style.setProperty("--filled",(slider.valueAsNumber-min)/(max-min)*100+"%");
      presets.forEach(x=>toggle(x,Number(x.dataset.gel)===water.gel));
      toggle($("water-end"),byLevel?water.level===max:water.gel===max);
      const above=m.max-(water.level??0);
      $("summit-gap").textContent=water.level===null?t("Relief trocken","Dry terrain"):
        (above===0?t("Pegel auf Gipfelhöhe · ","Water at summit · "):above>0?t("Höchste Zelle über Wasser · ","Highest cell above water · "):
        t("Wasser über höchster Zelle · ","Water above highest cell · "))+meters(Math.abs(Math.round(above)));
    }
    // At global scale the last dry cell can be smaller than a screen pixel.
    // Use an odd pixel count to sample the actual centre even at the last metre.
    function showSummit(){
      const box=$("summit-detail");
      box.hidden=water.wet<.995;
      if(box.hidden)return;
      const {model:m,width:W}=terrain;
      if(!terrain.peak){
        const i=terrain.z.indexOf(m.max);
        terrain.peak={lat:90-(Math.floor(i/W)+.5)*360/W,lon:((i%W)+.5)*360/W-180};
      }
      const {lat:a,lon:b}=terrain.peak;
      paint($("summit-view"),145,145,a,b,"local",40);
      const angle=v=>Math.abs(v).toLocaleString(lang,{maximumFractionDigits:2})+"°";
      $("summit-position").textContent=angle(a)+" N · "+angle(b)+(b<0?" W":t(" O"," E"));
      $("summit-step").textContent=water.level===m.max?t("1 m höher","Raise 1 m"):
        t("Zum Gipfel · ","Go to summit · ")+meters(m.max);
    }
    $("summit-step").onclick=()=>{
      byLevel=true;
      const peak=terrain.model.max;
      change({level:water.level===peak?peak+1:peak});
    };
    function refreshWater(){
      const m=terrain.model;
      water=request.level===undefined?m.flood(request.gel):
        m.atLevel(Math.max(m.min,Math.min(request.level,Math.floor(m.ceiling))));
      if(current?.kind==="coast")current.render($("research-panel"),water.gel);
      if(current?.render) $("research-panel").querySelector(".terrain-comparison")?.dispatchEvent(new Event("waterchange"));
      terrainHeight();
      syncWaterControls();
      showSummit();
      const alt=sites.map(cellAt);
      if($("shore-state")){
        const dry=alt.filter(h=>h!==-32768&&(water.level===null||h>=water.level)).length;
        $("shore-state").textContent=alt.includes(-32768)?t("Datenlücke an einem Modellort","Gap at a model site"):
          water.gel?t(dry+" von 3 Modellorten über Wasser",dry+" of 3 model sites above water"):t("Alle 3 Modellorte trocken","All 3 model sites dry");
      }
      if(current?.kind==="water")plots.forEach((el,i)=>{
        const r=sites[i],b=el.querySelector("b"),h=alt[i];
        toggle(el,current.index===i);
        paint(el.querySelector("canvas"),144,96,r.lat,r.lon,"local");
        b.textContent=h===-32768?"—":water.level===null?t("trocken","dry"):signed(h-water.level);
        b.classList.toggle("below",h!==-32768&&water.level!==null&&h<water.level);
      });
    }
    function change(next,quick=false){
      waterEdited=true;
      request=next;
      refreshWater();
      if(quick)queue();else draw();
    }
    function setDepth(gel){
      byLevel=false;
      change({gel});
    }
    chooseLayer.onclick=()=>{byLevel=false;syncWaterControls()};
    chooseLevel.onclick=()=>{byLevel=true;syncWaterControls()};
    $("water-end").onclick=()=>change(byLevel?{level:Number(slider.max)}:{gel:11000});
    let full,pending,wantsNative=false;
    const standard=t("Vergleichsraster · 18,56 km","Reference grid · 18.56 km");
    async function setNative(on){
      wantsNative=on;
      toggle(native,on);
      status.textContent=standard;
      if(on&&!full){
        status.textContent=t("Lade Originalraster …","Loading native grid …");
        if(pending)return;
        try{
          pending=loadNativeWater(n=>{
            if(wantsNative)status.textContent=t("Lade Originalraster · ","Loading native grid · ")+n+"/8";
          });
          full=await pending;
        }catch{
          if(wantsNative){
            status.textContent=t("Original nicht verfügbar. Vergleichsraster aktiv. Erneut versuchen.",
              "Native grid unavailable. Reference grid active. Try again.");
            wantsNative=false;
            toggle(native,false);
          }
          return;
        }finally{pending=null}
        if(!wantsNative)return;
      }
      terrain=on?full:standardTerrain;
      if(on)status.textContent=t("8.192 × 4.096 · 4,64 km · Profile im Vergleichsraster",
        "8,192 × 4,096 · 4.64 km · Profiles use the reference grid");
      native.textContent=on?t("Zum Vergleichsraster","Use reference grid"):
        t("Originalraster","Native grid")+(full?"":" · 32 MB");
      refreshWater();draw();
    }
    native.onclick=()=>setNative(!wantsNative);
    for(const [i,el] of plots.entries()){
      el.disabled=false;
      el.onclick=()=>atlas.open("water:"+(i+1));
    }
    for(const el of presets){
      el.disabled=false;
      el.onclick=()=>el.id==="water-start"?change({gel:0}):setDepth(Number(el.dataset.gel));
    }
    $("globe-view").onclick=()=>{cancelAnimationFrame(flight);flat=false;draw()};
    $("flat-view").onclick=()=>{cancelAnimationFrame(flight);flat=true;draw()};
    function reset(){
      cancelAnimationFrame(flight);
      waterEdited=false;
      byLevel=false;
      request={gel:current?.kind==="water"?310:0};
      flat=false;
      lat=current?.lat??26;lon=normal(current?.lon??14);
      refreshWater();draw();
    }
    $("default-view").onclick=reset;
    slider.value=0;slider.disabled=false;
    slider.oninput=()=>change(byLevel?{level:slider.valueAsNumber}:{gel:slider.valueAsNumber},true);
    function rotate(a,b){
      cancelAnimationFrame(flight);
      lat=Math.max(-90,Math.min(90,a));lon=normal(b);queue();
    }
    cx.onkeydown=e=>{
      if(e.key==="Home"){e.preventDefault();reset();return}
      const move={ArrowUp:[10,0],ArrowDown:[-10,0],ArrowLeft:[0,-10],ArrowRight:[0,10]}[e.key];
      if(move&&!flat){e.preventDefault();rotate(lat+move[0],lon+move[1])}
    };
    cx.onpointerdown=e=>{
      if(flat||!e.isPrimary||e.button!==0)return;
      cancelAnimationFrame(flight);
      cx.setPointerCapture(e.pointerId);
      drag={x:e.clientX,y:e.clientY,a:lat,b:lon,id:e.pointerId};
    };
    cx.onpointermove=e=>{
      if(!drag||drag.id!==e.pointerId)return;
      const units=145/cx.clientWidth;
      rotate(drag.a+(e.clientY-drag.y)*units,drag.b-(e.clientX-drag.x)*units);
    };
    cx.onlostpointercapture=()=>{drag=null};
    refreshWater();draw();
    document.querySelector(".tide").hidden=false;
    $("still").hidden=true;cx.hidden=false;
    document.querySelector(".switcher").hidden=false;

    const preview=$("radar-image"),overlay=$("radar-lines"),picker=$("radar-segment");
    const lineButton=$("radar-lines-toggle"),tag=$("radar-tag");
    const field=$("radar-field"),fieldNote=$("radar-field-note");
    const tracePlot=$("beta-trace"),traceButton=$("beta-toggle");
    const params=new URLSearchParams(location.search);
    let traceIndex={},traceMode=params.get("spur")==="1";
    function traceAvailable(){return !!traceIndex[current?.id]}
    function compare(){return traceMode&&traceAvailable()}
    function addMark(layer,s,kind){
      const el=document.createElementNS("http://www.w3.org/2000/svg","line");
      for(const name of ["x1","y1","x2","y2"])el.setAttribute(name,s[name]);
      if(kind)el.classList.add(kind);
      layer.append(el);
    }
    function prepareTrace(id){
      tracePlot.replaceChildren();
      const trace=traceIndex[id];
      if(!trace){traceMode=false;return}
      trace.projection.forEach(s=>addMark(tracePlot,s,"forecast"));
      trace.observed.forEach(s=>addMark(tracePlot,s,"observed"));
      const {bright,n}=trace.fixed,km=trace.observed.reduce((sum,s)=>sum+s.km,0);
      const length=km.toLocaleString(lang,{maximumFractionDigits:1});
      $("beta-count").textContent=t(bright+" von "+n+" Abschnitten der Vorhersage sind hell. ",
        bright+" of "+n+" predicted sections are bright. ")+(km?
        t("Lokal nachverfolgt · ","Locally traced · ")+length+" km.":
        t("Keine zusammenhängende Spur gefunden.","No connected track found."));
      for(const b of $("beta-nav").children)toggle(b,b.dataset.id===id);
    }
    const viewKeys=["view","layers","colours","query","hide","pegel","niveau","regler","gtdr","centre","map","extent","image","line","marks","look","zoom"];
    function currentUrl(){
      if(location.protocol==="file:")return;
      const link=new URL(location.href);
      for(const key of ["bild","kreuz","spur","punkt","pose",...viewKeys])link.searchParams.delete(key);
      link.hash="radar";
      if(current?.kind==="radar"){
        link.searchParams.set("bild",current.id);
        if(compare()&&marked&&fmap)link.searchParams.set("spur","1");
      }else if(["pair","cross"].includes(current?.kind)){
        link.searchParams.set("kreuz",current.id);
        link.hash="kreuzungen";
      }else if(current){
        link.searchParams.set("punkt",current.key);
        if(current.kind==="water")link.hash="wasser";
      }
      if(current?.mode==="joint")link.searchParams.set("pose","joint");
      return link;
    }
    function updateLink(){
      const link=currentUrl();
      if(!link)return;
      history.replaceState(history.state,"",link);
      syncLanguage();
    }
    function syncLanguage(){
      const link=document.querySelector(".lang");
      link.search=location.search;
      link.hash=location.hash;
    }
    let lineIndex={},segments=[],fmap=true,marked=true;
    function selectSegment(i){
      picker.selectedIndex=i;
      const line=segments[i];
      if(!line)return;
      [...overlay.children].forEach((el,k)=>el.classList.toggle("active",k===i));
      const format=n=>n.toLocaleString(lang,{maximumFractionDigits:1});
      const angle=(Math.round(line.deg*10)%1800+1800)%1800/10;
      $("radar-reading").textContent=format(line.km)+" km · "+format(angle)+t("° ab Nord","° from north");
      // Offset the number along the shorter screen axis of the segment.
      const x=(line.x1+line.x2)/2,y=(line.y1+line.y2)/2;
      const steep=Math.abs(line.y2-line.y1)>Math.abs(line.x2-line.x1)*1.5;
      const dx=steep?(x<.5?19:-19):0,dy=steep?0:(y<.5?19:-19);
      tag.style.left="clamp(14px,calc("+100*x+"% + "+dx+"px),100% - 14px)";
      tag.style.top="clamp(14px,calc("+100*y+"% + "+dy+"px),100% - 14px)";
      tag.textContent=i+1;
    }
    function syncLines(){
      const area=current?.field;
      const available=fmap&&(segments.length>0||!!area||compare());
      const show=fmap&&marked&&!compare()&&segments.length>0;
      lineButton.disabled=!available;
      toggle(lineButton,marked&&available);
      $("radar-values").hidden=!show;
      const loading=!preview.complete||!preview.naturalWidth;
      const plot=$("radar-plot");
      plot.querySelector(".image-ruler")?.remove();
      if(scales && !loading && current?.kind==="radar"){
        const ruler=document.createElement("span");
        ruler.className="image-ruler";
        plot.append(ruler);
        if(fmap){
          // The primary FMAP rasters come from the left-looking mosaic.
          scales.orientation(ruler,{centre:[current.lat,current.lon],side:"Left",
            point:area==="A4"?[875,250]:null});
          survey.windowFor(current.id).then(w=>{
            if(w && ruler.isConnected) ruler.append(scales.scaleBar(w.width*scales.cellKm));
          });
        }else{
          ruler.style.setProperty("--aspect",preview.naturalWidth/preview.naturalHeight);
          ruler.append(scales.scaleBar(preview.naturalWidth,{unit:"px"}));
        }
      }
      $("beta-row").hidden=!fmap||!traceAvailable();
      toggle(traceButton,compare()&&fmap);
      tracePlot.toggleAttribute("hidden",!fmap||!marked||!compare()||loading);
      $("beta-note").hidden=!fmap||!marked||!compare()||loading;
      overlay.toggleAttribute("hidden",!show||loading);
      tag.hidden=!show||loading;
      field.hidden=fieldNote.hidden=!(area&&fmap&&marked&&!loading);
      if(!field.hidden){
        // Same 2 × 4 layout used by tools/patterns.py for the independent shift test.
        field.style.left=(Number(area[1])-1)*25+"%";
        field.style.top=area[0]==="A"?"0":"50%";
        field.textContent=area;
        fieldNote.textContent=t("Goldener Rahmen · Prüffeld "+area+" aus dem separaten Vergleich der Bildverschiebungen.",
                                "Gold outline · field "+area+" from the separate image shift test.");
      }
    }
    function setPreview(useMap){
      fmap=useMap;
      const site=current,scene=site.context||site.id;
      const source="media/radar/"+(fmap?site.id+".webp":scene+".jpg");
      $("radar-plot").classList.toggle("context",!fmap);
      toggle($("radar-fmap"),fmap);
      toggle($("radar-jpl"),!fmap);
      preview.alt=fmap?site["name_"+lang]+" · Magellan FMAP · USGS":
        t("JPL-Übersicht der Region","JPL regional context")+" · "+scene;
      if(preview.getAttribute("src")!==source)preview.src=source;
      const info=$("radar-method");
      if(!fmap)info.textContent=t("JPL-Ansicht des Gebiets. Die Messung bezieht sich auf einen anderen Bildausschnitt.","JPL view of the region. The measured area covers a different footprint.");
      else if(!lineIndex[site.id])info.textContent=t("Die Linienmessung ist nicht verfügbar.","Line measurements unavailable.");
      else if(!segments.length)info.textContent=t("Hier erreichte keine Linie die Schwelle.","No line reached the threshold in this window.");
      else if(!marked)info.textContent=t("FMAP · Kontrast verstärkt. Markierungen ausgeblendet.","FMAP · Enhanced contrast. Marks hidden.");
      else info.textContent=t("FMAP · Kontrast verstärkt. Tippe auf eine weiße Linie. Türkis zeigt deine Auswahl. Die Software misst den Bildkontrast. Winkel ab Nord, 0° bis unter 180°.","FMAP · Enhanced contrast. Tap a white line. Cyan marks your selection. The software measures image contrast. Bearings run from 0° to just under 180°.");
      if(fmap&&marked&&segments.length===1)info.textContent=t("FMAP · Kontrast verstärkt. Türkis markiert die Linie, die der Detektor anhand des Bildkontrasts vorschlägt.",
          "FMAP · Enhanced contrast. Cyan marks the line proposed by the detector from image contrast.");
      if(fmap&&compare())info.textContent=marked?
        t("Der 113°-Test nutzt die Richtung der längsten Linie im Ausgangsbild. Die lokale Suche darf davon abweichen.",
          "The 113° test extends the longest line in the original window. The local search can change direction."):
        t("Markierungen ausgeblendet.","Marks hidden.");
      syncLines();
    }
    function prepareSegments(id){
      segments=lineIndex[id]||[];
      picker.replaceChildren();overlay.replaceChildren();
      segments.forEach((s,i)=>{
        addMark(overlay,s);
        picker.add(new Option(t("Linie ","Line ")+(i+1)+" / "+segments.length,i));
      });
      selectSegment(0);
    }
    // Hit testing in screen pixels allows a finger to select a fine line.
    overlay.onclick=e=>{
      const r=overlay.getBoundingClientRect();
      let nearest=-1,distance=14;
      segments.forEach(({x1,y1,x2,y2},i)=>{
        const x=e.clientX-r.left-x1*r.width,y=e.clientY-r.top-y1*r.height;
        const u=(x2-x1)*r.width,v=(y2-y1)*r.height;
        const t=Math.max(0,Math.min(1,(x*u+y*v)/(u*u+v*v||1)));
        const d=Math.hypot(x-t*u,y-t*v);
        if(d<distance){nearest=i;distance=d}
      });
      if(nearest>=0)selectSegment(nearest);
    };
    picker.onchange=()=>selectSegment(picker.selectedIndex);
    preview.onload=()=>{if(current?.kind==="radar")syncLines()};
    preview.onerror=()=>{
      if(current?.kind!=="radar")return;
      syncLines();
      $("radar-method").textContent=t("Radarbild konnte nicht geladen werden.","Radar image unavailable.");
    };
    $("radar-fmap").onclick=()=>{setPreview(true);updateLink()};
    $("radar-jpl").onclick=()=>{setPreview(false);updateLink()};
    lineButton.onclick=()=>{marked=!marked;setPreview(true);updateLink()};
    traceButton.onclick=()=>{traceMode=!traceMode;marked=true;setPreview(true);updateLink()};

    function showImage(site){
      prepareSegments(site.id);
      prepareTrace(site.id);
      setPreview(fmap);
      $("radar-atlas").href="VENUS-01.html#"+site.id;
      $("radar-source").href=site.source;
      $("radar-source").textContent="NASA/JPL · "+(site.context||site.id)+" ↗";
    }
    const crossImage=$("cross-image"),crossPlot=$("cross-plot");
    const crossOverlay=$("cross-overlay"),rightButton=$("cross-right"),markButton=$("cross-mark"),zoomButton=$("cross-zoom");
    let crossZoom=true,crossMarked=true,crossRight=false,threshold,controls;
    function showPair(site,look,size){
      const score=crossRight?site.rightScore:site.score;
      $("score-label").textContent=look+t(" · Graustufen"," · grey levels");
      $("cross-score").textContent=score==null?"—":score.toLocaleString(lang);
      $("angle-label").textContent=t("Spiegel · links","Mirror · left");
      $("cross-angle").textContent=site.mirror.toLocaleString(lang);
      $("cross-caption").textContent=look+" · "+size+t(" · Kontrast verstärkt · Feste Prüfstrecken von 2,7 und 1,6 km bei rund 82° ab Nord",
        " · Enhanced contrast · Fixed test lengths of 2.7 and 1.6 km at about 82° from north");
      if(crossRight){
        $("cross-result").textContent=(score==null?t("Datenlücke im Gegenblick. ","Data gap in the opposite look. "):
          t("Gegenblick mit unveränderter Schablone am selben Ort. ","Opposite look with the same template in the same position. "))+
          t("Im Linksblick beträgt der Kontrast "+site.score.toLocaleString(lang)+" Graustufen.",
            "The left look shows a contrast of "+site.score.toLocaleString(lang)+" grey levels.");
      }else{
        let result=t("Wir messen die mittleren 60 % beider Prüfstrecken. Der schwächste Kontrast zu den Seiten zählt.",
          "We measure the middle 60% of each test line. The weakest contrast against either side counts.");
        if(Number.isFinite(site.fullSpan)){
          const full=site.fullSpan.toLocaleString(lang);
          result+=t(" Über die volle Länge ergibt sich ein Wert von "+full+" Graustufen.",
            " Over the full length the score is "+full+" grey levels.");
        }
        const neighbours=["N","E","S","W"].map(key=>site.onePixel?.[key]);
        if(score>=threshold&&neighbours.every(v=>Number.isFinite(v)&&v<threshold)){
          result+=t(" Schon ein Pixel Versatz der ganzen Schablone nach Norden, Osten, Süden oder Westen senkt den Wert unter "+threshold+".",
            " Moving the whole template just one pixel north, east, south or west drops the score below "+threshold+".");
        }
        $("cross-result").textContent=result;
      }
      const shifts=site.exceed?t("Bei "+site.exceed+" von "+controls+" Versätzen ist der Kontrast mindestens ebenso hoch.",
        site.exceed+" of "+controls+" shifts scored at least as high as the original."):
        t("Alle "+controls+" Versätze sind schwächer.","All "+controls+" shifts scored lower.");
      $("cross-control").textContent=t("Im Linksblick spiegeln oder verschieben wir die kurze Linie. Für jede Variante zählt der höchste Wert im ganzen Bild. ",
        "In the left look we mirror or shift the short line. Each variant gets its highest score across the entire image. ")+shifts;
    }
    function crossVisibility(){
      const loaded=crossImage.complete&&crossImage.naturalWidth>0;
      crossOverlay.toggleAttribute("hidden",!loaded||!crossMarked);
      $("cross-error").hidden=!crossImage.complete||loaded;
    }
    crossImage.onload=crossImage.onerror=crossVisibility;
    function drawCross(){
      const site=current,{width,height,axes}=site;
      const x=site.x*width,y=site.y*height;
      // Crop in corrected pixels. Clamp at the edges instead of moving the test point.
      const w=crossZoom?Math.min(160,width):width,h=crossZoom?Math.min(160,height):height;
      const left=Math.max(0,Math.min(x-w/2,width-w)),top=Math.max(0,Math.min(y-h/2,height-h));
      crossPlot.style.aspectRatio=w+" / "+h;
      crossPlot.querySelector(".radar-scale")?.remove();
      crossPlot.querySelector(".radar-gyro")?.remove();
      if(scales){
        crossPlot.append(scales.scaleBar(w*scales.cellKm));
        scales.orientation(crossPlot,{centre:[site.lat,site.lon],side:crossRight?"Right":"Left",
          point:[1000*(x-left)/w,1000*(y-top)/h]});
      }
      Object.assign(crossImage.style,{left:-100*left/w+"%",top:-100*top/h+"%",width:100*width/w+"%",height:100*height/h+"%"});
      const src=crossRight?site.rightImage:site.image;
      if(crossImage.getAttribute("src")!==src)crossImage.src=src;
      crossImage.loading="eager";
      const look=crossRight?t("Gegenblick","Opposite look"):t("Linksblick","Left look");
      crossImage.alt=site["name_"+lang]+" · Magellan FMAP · "+look;
      crossOverlay.setAttribute("viewBox",[left,top,w,h].join(" "));
      crossOverlay.replaceChildren();
      for(const b of site.bars||[])addMark(crossOverlay,{
        x1:b.x1*width,y1:b.y1*height,x2:b.x2*width,y2:b.y2*height
      },"bar");
      for(const axis of axes||[]){
        // Bearings run clockwise from north. SVG y increases southwards.
        const dx=Math.sin(axis*rad),dy=-Math.cos(axis*rad);
        for(const sign of [-1,1])addMark(crossOverlay,{
          x1:x+sign*8*dx,y1:y+sign*8*dy,x2:x+sign*29*dx,y2:y+sign*29*dy
        });
      }
      crossVisibility();
      toggle(markButton,crossMarked);toggle(zoomButton,crossZoom);toggle(crossPlot,crossZoom);
      rightButton.hidden=!site.rightImage;
      toggle(rightButton,crossRight);
      const degrees=a=>a.toLocaleString(lang)+"°",size=w+" × "+h+" px";
      $("cross-explain").hidden=!!site.bars;
      $("bars-explain").hidden=!site.example;
      $("pairs-explain").hidden=site.kind!=="pair"||!!site.example;
      if(site.kind==="pair"&&!site.example)return showPair(site,look,size);
      $("score-label").textContent=site.bars?t("obere Linie","upper line"):t("Graustufen","grey levels");
      $("angle-label").textContent=site.bars?t("untere Linie","lower line"):t("Schnittwinkel","crossing angle");
      if(site.bars){
        const [upper,lower]=site.bars;
        const km=b=>b.km.toLocaleString(lang,{maximumFractionDigits:1})+" km";
        $("cross-score").textContent=km(upper);
        $("cross-angle").textContent=km(lower);
        $("cross-caption").textContent=look+" · "+size+t(" · Kontrast verstärkt · Von Hand markiert"," · Enhanced contrast · Marked by hand");
        $("cross-result").textContent=t("Beide Linien sind kürzer als 4,5 km. Erst bei dieser Länge setzt die automatische Suche nach einzelnen Geraden ein.",
          "Both lines are shorter than 4.5 km, the minimum length in the automatic search for individual straight lines.");
        $("cross-control").textContent=t("Lernbeispiel aus Atla Regio, separat ausgewählt. Schon zwei Pixel seitlicher Versatz können den Kontrast umkehren.",
          "A separately selected example from Atla Regio. A sideways shift of just two pixels can reverse the contrast.");
        return;
      }
      $("cross-caption").textContent=look+" · "+size+t(" · Kontrast verstärkt · Achsen "," · Enhanced contrast · Axes ")+
        axes.map(degrees).join(" / ")+t(" ab Nord"," from north");
      $("cross-angle").textContent=degrees(site.angle);
      const score=crossRight?site.rightScore:site.score;
      $("cross-score").textContent=score==null?"—":score.toLocaleString(lang);
      const result=score==null?t("Datenlücke am Prüfpunkt.","Data gap at the test point."):
        score>=threshold?t("Der schwächste Abschnitt erreicht die Schwelle von "+threshold+" Graustufen.",
          "The weakest section meets the threshold of "+threshold+" grey levels."):
          t("Der schwächste Abschnitt bleibt unter der Schwelle von "+threshold+" Graustufen.",
            "The weakest section falls below the threshold of "+threshold+" grey levels.");
      $("cross-result").textContent=(crossRight?
        t("Prüfschablone im Gegenblick. Ort und Achsen bleiben gleich. ","Opposite look with the same test point and axes. "):"")+result;
      const n=site.exceed;
      const contrast=site.score>=threshold?t("Schwelle erreicht","threshold met"):t("unter der Schwelle","below threshold");
      const comparison=n?t(n+" von "+controls+" räumlich versetzten Prüfungen waren mindestens ebenso stark.",
        n+" of "+controls+" shifted tests scored at least as high."):
        t("Alle "+controls+" räumlich versetzten Prüfungen waren schwächer.","All "+controls+" shifted tests scored lower.");
      $("cross-control").textContent=t("Linksblick · ","Left look · ")+contrast+". "+comparison+
        t(" Kein Signifikanztest."," This is not a significance test.");
    }
    markButton.onclick=()=>{crossMarked=!crossMarked;toggle(markButton,crossMarked);crossVisibility()};
    crossPlot.onclick=zoomButton.onclick=()=>{crossZoom=!crossZoom;drawCross()};
    rightButton.onclick=()=>{crossRight=!crossRight;drawCross()};
    const read=async name=>{
      try{
        const response=await fetch("media/radar/"+name+".json",["context","priorities"].includes(name)?{cache:"no-cache"}:{});
        if(response.ok)return await response.json();
      }catch(error){console.warn(name,error)}
      return {};
    };
    const [data,lines,beta,traces,checks,pairs,context,priorities]=await Promise.all(
      ["ratings","lines","beta-lines","beta-trace","crossings","atla-pairs","context","priorities"].map(read));
    lineIndex={...lines,...beta};
    traceIndex=traces;
    const records=sites.map((site,index)=>({...site,kind:"water",index,id:String(index+1),
      name:t("Modellküste ","Model shore ")+(index+1),aliases:"Modellküste Model shore"}));
    for(const [kind,rows] of [["radar",data.sites],["cross",checks.sites],["pair",pairs.sites]]){
      if(!Array.isArray(rows))continue;
      for(const r of rows){
        records.push({...r,kind,keywords:kind==="radar"&&traces[r.id]?"113° Beta":""});
      }
    }
    if(checks.example)records.push({...checks.example,kind:"pair",example:true});
    try{
      const hydro={z, state:()=>water, setDepth};
      const localized=researchRecords(context,lang,data.sites,hydro,{scales,collection,priorities});
      const alternate=researchRecords(context,lang==="de"?"en":"de",data.sites);
      for(const [i,r] of localized.entries()){
        const other=alternate[i];
        if(other?.id===r.id&&other.kind===r.kind)r.aliases=other.name+" "+other.keywords;
        records.push(r);
      }
    }
    catch(error){console.warn("Research index unavailable",error)}

    const comparison=import("./jpl-comparison.mjs?v=scale1")
      .then(module=>module.mount($("selection"),t))
      .catch(error=>console.warn("JPL comparison unavailable",error));
    function select(site,centre,write){
      const changed=current!==site||!!site?.setMode;
      $("share-status").hidden=true;
      current=site;
      const kind=site?.kind;
      comparison.then(show=>{
        if(!show || current!==site) return;
        const window=site?.priority?.window || (kind==="radar" && site.id);
        show(window ? {lat:site.lat,lon:site.lon,window,side:site.priority?.side||site.side||""} : null);
      });
      $("radar-panel").hidden=kind!=="radar";
      $("cross-panel").hidden=kind!=="cross"&&kind!=="pair";
      $("water-panel").hidden=kind!=="water";
      $("research-panel").hidden=!site?.render;
      if(site){
        if(kind==="radar"){
          if(changed)showImage(site);
        }else if(kind==="cross"||kind==="pair"){
          if(changed){
            crossRight=false;crossMarked=true;crossZoom=true;
            ({threshold,controls}=kind==="pair"?pairs:checks);
            document.querySelector("#cross-panel .radar-links a").href=kind==="pair"&&!site.example?
              "https://github.com/AlexanderR1991/VENUS/tree/main/research/atla-pairs":
              "https://github.com/AlexanderR1991/VENUS/tree/main/research/crossings";
            drawCross();
          }
        }else if(kind==="water"){
          if(!waterEdited)request={gel:310};
          refreshWater();
        }else if(changed)site.render($("research-panel"),water.gel);
      }
      terrainHeight();
      if(write)updateLink();
      if(site&&centre)moveTo(site,write);
      else {cancelAnimationFrame(flight);draw()}
    }
    atlas=planetAtlas(records,priorities,lang,select,data.scale||[]);
    for(const r of records)if(r.setMode){
      r.switchPose=mode=>{
        r.setMode(mode);
        atlas.open(r.key);
        $("research-panel").querySelector('[data-pose="'+r.mode+'"]')?.focus({preventScroll:true});
      };
    }
    function focusLink(link,kind){
      const first=records.find(r=>r.kind===kind);
      if(!first)return;
      const params=new URLSearchParams({punkt:first.key,view:"1",layers:kind,centre:[first.lat,+normal(first.lon).toFixed(6)].join(",")});
      link.href="?"+params+"#radar";
      const count=context[kind].length;
      link.querySelector("span").textContent=kind==="visual"?"("+count+")":count;
      link.hidden=false;
      link.onclick=e=>{
        if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
        e.preventDefault();
        history.pushState(null,"",link.href);
        atlas.only(kind,first.key);
        $("radar").scrollIntoView({block:"start"});
      };
    }
    const findings=$("focus-findings");
    if(findings){
      focusLink(findings,"finding");
      if(context.visual?.length){
        const visual=document.createElement("a");
        visual.id="focus-visual";
        visual.append(t("Prüfhinweise ","Review notes "),document.createElement("span"));
        focusLink(visual,"visual");
        findings.after(visual);
      }
    }
    // Older survey links used the pyramid layer for archived measurements too.
    const formKey=id=>!atlas.has("pyramid:"+id)&&atlas.has("archive:"+id)?"archive:"+id:"pyramid:"+id;
    const focusPyramid=(id,mode)=>{
      const key=formKey(id);
      const r=records.find(item=>item.key===key);
      if(!r)return;
      r.setMode(mode);
      atlas.only(r.kind,r.key);
    };
    for(const link of document.querySelectorAll("[data-pyramid]")){
      link.addEventListener("click",event=>{
        if(event.ctrlKey||event.metaKey||event.shiftKey||!atlas.has(formKey(link.dataset.pyramid)))return;
        event.preventDefault();
        history.pushState(null,"",link.href);
        focusPyramid(link.dataset.pyramid,link.dataset.pose);
        if(!link.closest(".flight"))$(book?"radar":"atlas").scrollIntoView();
        if(matchMedia("(max-width:740px)").matches)$("selection").scrollIntoView({block:"start"});
      });
    }
    for(const [id,label] of [["BETA-N",t("Nord","North")],["PIA00205","Start"],
                             ["BETA-E",t("Ost","East")],["BETA-SE",t("Südost","SE")]]){
      if(!atlas.has("radar:"+id))continue;
      const b=document.createElement("button");
      b.type="button";b.dataset.id=id;b.textContent=label;
      b.onclick=()=>{traceMode=true;marked=true;atlas.open("radar:"+id);setPreview(true);updateLink()};
      $("beta-nav").append(b);
    }
    for(const [id,key] of [["atla-example","pair:ATLA-2"],["danu","pair:PAIR-PIA00249"],
                           ["tellus","pyramid:T13"],["shore","water:1"],["trace-link","radar:BETA-N"]]){
      if(!$(id)||!atlas.has(key))continue;
      $(id).hidden=false;
      $(id).onclick=e=>{
        if(e.ctrlKey||e.metaKey||e.shiftKey)return;
        e.preventDefault();
        if(book)history.pushState(null,"",$(id).href);
        if(id==="shore")setDepth(310);
        if(id==="tellus"&&book)focusPyramid("T13","single");
        else atlas.open(key);
        if(id==="trace-link"){traceMode=true;marked=true;setPreview(true);updateLink()}
        if(book)$("radar").scrollIntoView({block:"start"});
        else $("selection").scrollIntoView({block:"start"});
      };
    }
    // The address bar keeps the short legacy link. A full snapshot is opt-in.
    function snapshotURL(){
      const link=currentUrl(),p=link.searchParams;
      for(const k of [...p.keys()])if(!["punkt","bild","kreuz","spur","pose"].includes(k))p.delete(k);
      p.set("view","1");
      if(request.level!==undefined)p.set("niveau",request.level);
      else p.set("pegel",request.gel);
      if(byLevel)p.set("regler","niveau");
      if(wantsNative)p.set("gtdr","8192");
      p.set("centre",[lat.toFixed(5),lon.toFixed(5)].join(","));
      if(flat)p.set("map","1");
      if(survey.value()!==null)p.set("extent",survey.value());
      atlas.snapshot(p);
      if(current.kind==="radar"){
        if(compare())p.set("spur","1");
        if(!fmap)p.set("image","jpl");
        if(!marked)p.set("marks","0");
        if(picker.selectedIndex>0)p.set("line",picker.selectedIndex);
      }
      if(["pair","cross"].includes(current.kind)){
        if(crossRight)p.set("look","right");
        if(!crossZoom)p.set("zoom","0");
        if(!crossMarked)p.set("marks","0");
      }
      return link;
    }
    const language=document.querySelector(".lang");
    function translateView(){
      if(!current||location.protocol==="file:")return;
      const link=snapshotURL();
      language.search=link.search;
      // On the landing page an empty fragment means the opening, not the globe.
      const inAtlas=["#radar","#kreuzungen","#wasser"].includes(location.hash)
        || (!book && !location.hash);
      language.hash=inAtlas ? link.hash : location.hash;
    }
    // Serialize only when following a language link or explicitly sharing.
    for(const action of ["focus","pointerdown","click","contextmenu"])
      language.addEventListener(action,translateView);
    const invalidateShare=event=>{
      if(!$("share-status").hidden && !event.target.closest?.("#share-view,#share-status"))
        $("share-status").hidden=true;
    };
    for(const action of ["input","change","click","keydown","pointerdown"])
      document.addEventListener(action,invalidateShare,true);
    $("share-view").onclick=async()=>{
      if(!current)return;
      const link=snapshotURL();
      const status=$("share-status");
      status.hidden=false;status.replaceChildren();
      const input=document.createElement("input");
      input.readOnly=true;input.value=link.href;
      input.setAttribute("aria-label",t("Link zur Ansicht","View link"));
      input.onfocus=()=>input.select();
      const label=document.createElement("span");
      status.append(label,input);
      try{
        await navigator.clipboard.writeText(link.href);
        label.textContent=t("Link kopiert · einschließlich Filter und Suchbegriff","Link copied · includes filters and search");
      }catch{
        label.textContent=t("Link mit Filter und Suche auswählen und kopieren","Select and copy the link, including filters and search");
        input.focus();
      }
    };
    function restoreView(p,key){
      cancelAnimationFrame(flight);
      const gel=Number(p.get("pegel")),level=Number(p.get("niveau"));
      byLevel=p.get("regler")==="niveau";
      if(p.has("niveau")&&Number.isInteger(level)&&level>=-2951&&level<=12000){
        request={level};waterEdited=true;
      }else if(p.has("pegel")&&Number.isInteger(gel)&&gel>=0&&gel<=11000&&gel%10===0){
        request={gel};waterEdited=true;
      }
      if(wantsNative!==(p.get("gtdr")==="8192"))setNative(p.get("gtdr")==="8192");
      refreshWater();
      flat=p.get("map")==="1";
      atlas.restore(p,key);
      const ll=(p.get("centre")||"").split(",").map(Number);
      if(ll.length===2&&ll.every(Number.isFinite)&&Math.abs(ll[0])<=90&&Math.abs(ll[1])<=180)
        [lat,lon]=ll;
      if(current?.kind==="radar"){
        traceMode=p.get("spur")==="1";marked=p.get("marks")!=="0";
        setPreview(p.get("image")!=="jpl");
        const i=Number(p.get("line"));
        if(Number.isInteger(i)&&i>=0&&i<segments.length)selectSegment(i);
      }else if(["pair","cross"].includes(current?.kind)){
        crossRight=!!current.rightImage&&p.get("look")==="right";
        crossMarked=p.get("marks")!=="0";crossZoom=p.get("zoom")!=="0";
        drawCross();
      }
      survey.restore(p.get("extent"));
      refreshWater();
      syncLanguage();
    }
    function followLink(initial){
      const p=new URLSearchParams(location.search);
      const h=location.hash;
      if(!["#wasser","#kueste","#radar","#radar-panel","#kreuzungen","#cross-panel"].includes(h)&&!initial)return;
      let key=p.get("punkt");
      const waterLink=h==="#wasser"||h==="#kueste",crossLink=h==="#kreuzungen"||h==="#cross-panel";
      if(waterLink)key=key?.startsWith("water:")?key:"water:1";
      else if(crossLink||(!waterLink&&p.has("kreuz")&&p.get("view")==="1")){
        const id=p.get("kreuz")||records.find(r=>r.kind==="cross")?.id;
        key=((id===checks.example?.id||id?.startsWith("PAIR-"))?"pair:":"cross:")+id;
      }else if(!key||key.startsWith("water:"))key="radar:"+(p.get("bild")||records.find(r=>r.kind==="radar")?.id);
      if(key.startsWith("pyramid:")){
        key=formKey(key.slice("pyramid:".length));
        if(key.startsWith("archive:")&&p.has("layers")){
          p.set("layers",p.get("layers").split(",").map(k=>k==="pyramid"?"archive":k).join(","));
        }
      }
      records.find(r=>r.key===key)?.setMode?.(p.get("pose"));
      if(p.get("view")==="1"&&atlas.has(key))return restoreView(p,key);
      if(!atlas.open(key,waterLink||crossLink||!!p.get("bild")||!!p.get("punkt"),false))atlas.start();
      if(!initial&&["#wasser","#radar","#kreuzungen"].includes(h))updateLink();
      else syncLanguage();
    }
    // pushState between atlas records can leave the fragment unchanged.
    window.addEventListener("popstate",()=>followLink(false));
    window.addEventListener("hashchange",()=>followLink(false));
    window.addEventListener("resize",queue);
    followLink(true);
    if(!data.sites||!checks.sites||!pairs.sites||!context.pyramid||!context.archive||atlas.missingPriorities){
      $("atlas-fallback").hidden=false;
      $("atlas-fallback").firstChild.textContent=atlas.missingPriorities?
        t("Prüfprioritäten sind nur unvollständig verfügbar. ","Some review priorities are unavailable. "):
        t("Einige Messreihen fehlen. ","Some datasets are unavailable. ");
    }
  }catch(error){
    $("atlas-fallback").hidden=false;
    $("atlas-fallback").firstChild.textContent=t("Atlas unvollständig. ","Atlas incomplete. ");
    $("move").textContent=t("Standbild · Höhenraster konnte nicht geladen werden.","Still image · elevation data unavailable.");
    console.error(error);
  }
})();

// A missing research summary must never delay or disable the globe.
(async function showScanProgress(){
  try{
    const response=await fetch("media/radar/scan-progress.json", {cache:"no-cache"});
    if(!response.ok)return;
    const {method,percent,areaKm2,windows,review,visual}=await response.json();
    if(method!=="pyramid-grid-v1"||!Number.isFinite(percent)||percent<0||percent>100||
        !Number.isSafeInteger(areaKm2)||areaKm2<0||!Number.isSafeInteger(windows)||windows<0)return;
    const locale=de?"de-DE":"en-US";
    const text=percent.toLocaleString(locale,{minimumFractionDigits:4,maximumFractionDigits:4})+(de?" %":"%");
    $("scan-percent").textContent=text;
    $("scan-count").textContent=windows.toLocaleString(locale);
    $("scan-area").textContent="≈ "+areaKm2.toLocaleString(locale)+" km²";
    $("scan-track").setAttribute("aria-valuenow",percent);
    $("scan-track").setAttribute("aria-valuetext",text);
    $("scan-zoom").hidden=percent>=1;
    const panel=$("scan-progress");
    panel.style.setProperty("--coverage",percent+"%");
    panel.hidden=false;
    const count=$("gallery-count");
    if(count&&Number.isSafeInteger(visual?.views)&&visual.views>=0)count.textContent=visual.views.toLocaleString(locale);
    const line=$("scan-review");
    if(line && review){
      const format=n=>n.toLocaleString(locale);
      const n=format(review.views), a=format(review.nine), b=format(review.reverseNine), missing=format(review.reverseMissing);
      const pairs=format(review.pairedTests), passed=format(review.pairPass);
      line.textContent=de?
        n+" Ansichten im Nachtest. "+b+" von "+a+" stabilen Richtungspaaren halten auch im Gegenblick in allen neun Ausschnitten. Für "+missing+" fehlt der Gegenwert. Bei "+passed+" von "+pairs+" Prüfungen erreichte eine Pyramidenform in beiden Blicken die Schwelle.":
        n+" views rechecked. "+b+" of "+a+" stable direction pairs also persist in all nine opposite crops. For "+missing+", the opposite score is missing. In "+passed+" of "+pairs+" tests, a pyramid template reached the threshold in both views.";
      if(visual){
        const views=format(visual.views), alerts=format(visual.alerts);
        line.textContent+=de?
          " Bei der Sichtung von "+views+" Ansichten fielen "+alerts+" Bildmuster zur Nachprüfung auf.":
          " Visual screening of "+views+" views flagged "+alerts+" patterns for follow-up.";
      }
    }
  }catch(error){console.warn("Scan coverage unavailable",error)}
})();
