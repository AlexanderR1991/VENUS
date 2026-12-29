/* Orthographic globe / equirectangular map. Colours and illumination are illustrative. */
function waterView(z) {
  "use strict";
  const W=2048,H=1024,rad=Math.PI/180,clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
  const missing=-32768;
  const light=new Float32Array(W*H);
  for(let i=0;i<z.length;i++){
    const x=i%W;
    const elevation=j=>z[j]===missing||z[j]===undefined?z[i]:z[j];
    const dx=elevation(i+(x===W-1?1-W:1))-elevation(i+(x===0?W-1:-1));
    const dy=elevation(i+W)-elevation(i-W);
    light[i]=clamp((dx*.8+dy*.6)/1400,-.42,.43);
  }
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
        const x=Math.floor(W*(1.5+b/(2*Math.PI)))%W,y=clamp(Math.floor(H*(.5-a/Math.PI)),0,1023);
        const pos=y*W+x,el=z[pos];
        bytes[k+3]=255;
        if(el===missing){
          const grey=(((x+y)>>3)&1)?54:43;
          bytes[k]=grey;bytes[k+1]=grey+1;bytes[k+2]=grey+13;continue;
        }
        const dh=dry?el:el-level;
        const q=3*clamp(Math.floor(dh)+4500,0,16383);
        const ocean=!dry&&dh<0;
        const shade=1+light[pos]*(ocean ? .19 : 1);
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
  return {z,model,sites};
})();

(async function start(){
  const cx=$("ocean"),pane=$("projection"),slider=$("water-depth");
  const plots=[...document.querySelectorAll(".place")],pins=[...document.querySelectorAll(".pin")];
  const presets=[...document.querySelectorAll("[data-gel]")],t=(a,b)=>de?a:b;
  const normal=x=>((x+180)%360+360)%360-180, rad=Math.PI/180;
  const signed=x=>(Math.round(x)>0?"+":"")+Math.round(x)+" m";
  const fmt=new Intl.NumberFormat(de?"de-DE":"en-US",{minimumFractionDigits:1,maximumFractionDigits:1,style:"percent"});
  function toggle(e,v){e.setAttribute("aria-pressed",String(v))}
  try{
    const {z,model,sites}=await venusTerrain;
    const render=waterView(z);
    let lat=8,lon=-35,flat=false,chosen=-1,drag,frame,timer;
    let water=model.flood(310),layer="water",waterEdited=false;
    const radarPins=[],crossPins=[],places=$("radar-place"),lang=de?"de":"en";
    let images=[],selected=0,crossings=[],crossIndex=0;
    const waterPose={lat,lon,flat};
    const fingers=t("Ziehen oder Pfeiltasten zum Drehen","Drag or use arrow keys to rotate");
    function paint(canvas,w,h,a,b,style){
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      const context=canvas.getContext("2d");
      const data=context.createImageData(w,h);
      render(data.data,w,h,a,b,water.level,style,195);
      context.putImageData(data,0,0);
    }
    function draw(quick=false){
      const size=quick?320:flat?1200:800;
      paint(cx,size,flat?size/2:size,lat,lon,flat?"map":"globe");
      const c=Math.cos(lat*rad),s=Math.sin(lat*rad);
      pane.classList.toggle("flat",flat);
      toggle($("globe-view"),!flat);
      toggle($("flat-view"),flat);
      const hint=flat?t("Norden oben · 0° in der Mitte","North up · 0° at centre"):fingers;
      $("move").textContent=hint+(layer!=="water"&&water.level===null?t(" · Höhenmodell mit Datenlücken"," · Elevation model with gaps"):t(" · Farben simuliert"," · Simulated colours"));
      cx.setAttribute("aria-label",flat?t("Weltkarte · Norden oben","Global map · north up"):fingers);
      function project(site){
        const a=site.lat*rad,d=(site.lon-lon)*rad,ca=Math.cos(a),sa=Math.sin(a);
        const x=flat?normal(site.lon)/180:ca*Math.sin(d);
        const y=flat?site.lat/90:sa*c-ca*s*Math.cos(d);
        if(!flat&&s*sa+c*ca*Math.cos(d)<0)return null;
        return [(1+x)/2,(1-y)/2];
      }
      if(layer!=="water"){
        const [points,buttons,active]=layer==="cross"?[crossings,crossPins,crossIndex]:[images,radarPins,selected];
        const w=cx.clientWidth,h=cx.clientHeight,placed=[];
        // Keep the selected point on its coordinates. Leader lines connect
        // neighbouring markers to their true position, also on a small map.
        const order=[active,...points.keys()].filter((id,i)=>!i||id!==active);
        for(const i of order){
          const pin=buttons[i],point=project(points[i]);
          pin.hidden=!point;
          toggle(pin,i===active);
          if(!point)continue;
          const x=point[0]*w,y=point[1]*h;
          let px=x,py=y;
          for(let k=0;k<36;k++){
            if(placed.every(([a,b])=>Math.hypot(px-a,py-b)>=28))break;
            const r=29*(1+Math.floor(k/12)),angle=(k%12)*Math.PI/6;
            px=Math.max(0,Math.min(w,x+r*Math.sin(angle)));
            py=Math.max(0,Math.min(h,y+r*Math.cos(angle)));
          }
          placed.push([px,py]);
          pin.style.left=px+"px";pin.style.top=py+"px";
          pin.style.setProperty("--line-length",Math.hypot(x-px,y-py)+"px");
          pin.style.setProperty("--angle",Math.atan2(y-py,x-px)+"rad");
        }
      }else sites.forEach((site,i)=>{
        const point=project(site),pin=pins[i];
        pin.hidden=!point;
        if(point){
          pin.style.left=point[0]*100+"%";
          pin.style.top=point[1]*100+"%";
        }
        toggle(pin,i===chosen);toggle(plots[i],i===chosen);
      });
    }
    function queue(){
      cancelAnimationFrame(frame);clearTimeout(timer);
      frame=requestAnimationFrame(()=>draw(true));
      timer=setTimeout(()=>{cancelAnimationFrame(frame);draw()},140);
    }
    function refreshWater(){
      // Both radar layers start dry. An edited level follows the user between tabs.
      if(!waterEdited)slider.value=layer==="water"?310:0;
      water=model.flood(Number(slider.value));
      $("depth").value=water.gel+" m";
      const share=fmt.format(water.wet);
      $("fraction").textContent=share;
      $("water-cover").textContent=share+t(" Meer"," sea");
      slider.setAttribute("aria-valuetext",water.gel+" m · "+$("water-cover").textContent);
      slider.style.setProperty("--filled",water.gel/Number(slider.max)*100+"%");
      $("level").textContent=water.level===null?"—":signed(water.level);
      presets.forEach(x=>toggle(x,Number(x.dataset.gel)===water.gel));
      if(layer==="water")plots.forEach((el,i)=>{
        const r=sites[i],b=el.querySelector("b");
        paint(el.querySelector("canvas"),144,96,r.lat,r.lon,"local");
        b.textContent=water.level===null?t("trocken","dry"):signed(r.alt-water.level);
        b.classList.toggle("below",water.level!==null&&r.alt<water.level);
      });
    }
    function change(quick=false){
      waterEdited=true;
      refreshWater();
      if(quick)queue();else draw();
    }
    function centre(index){
      chosen=index;lat=index<0?8:sites[index].lat;
      lon=index<0?-35:normal(sites[index].lon);
      flat=false;draw();
    }
    for(const [i,el] of plots.entries()){
      el.disabled=false;
      el.onclick=pins[i].onclick=()=>centre(i);
    }
    for(const el of presets){
      el.disabled=false;
      el.onclick=()=>{slider.value=el.dataset.gel;change()};
    }
    $("globe-view").onclick=()=>{flat=false;draw()};
    $("flat-view").onclick=()=>{flat=true;draw()};
    function reset(){
      waterEdited=false;
      refreshWater();
      if(layer==="cross"){crossZoom=false;crossMarked=true;crossRight=false;showCross(0)}
      else if(layer==="radar")showImage(0,true);
      else centre(-1);
    }
    $("default-view").onclick=reset;
    slider.value=310;slider.disabled=false;
    slider.oninput=()=>change(true);
    function rotate(a,b){
      lat=Math.max(-90,Math.min(90,a));lon=normal(b);if(layer==="water")chosen=-1;queue();
    }
    cx.onkeydown=e=>{
      if(e.key==="Home"){e.preventDefault();if(layer!=="water")reset();else centre(-1);return}
      const move={ArrowUp:[10,0],ArrowDown:[-10,0],ArrowLeft:[0,-10],ArrowRight:[0,10]}[e.key];
      if(move&&!flat){e.preventDefault();rotate(lat+move[0],lon+move[1])}
    };
    cx.onpointerdown=e=>{
      if(flat||!e.isPrimary||e.button!==0)return;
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
    function traceAvailable(){return !!traceIndex[images[selected]?.id]}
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
    function updateLink(){
      if(location.protocol==="file:")return;
      const link=new URL(location.href);
      link.searchParams.delete("kreuz");
      link.searchParams.set("bild",images[selected].id);
      if(compare()&&marked&&fmap)link.searchParams.set("spur","1");
      else link.searchParams.delete("spur");
      link.hash="radar";
      history.replaceState(history.state,"",link);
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
      const area=images[selected]?.field;
      const available=fmap&&(segments.length>0||!!area||compare());
      const show=fmap&&marked&&!compare()&&segments.length>0;
      lineButton.disabled=!available;
      toggle(lineButton,marked&&available);
      $("radar-values").hidden=!show;
      const loading=!preview.complete||!preview.naturalWidth;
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
      const site=images[selected],scene=site.context||site.id;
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
    preview.onload=syncLines;
    $("radar-fmap").onclick=()=>{setPreview(true);updateLink()};
    $("radar-jpl").onclick=()=>{setPreview(false);updateLink()};
    lineButton.onclick=()=>{marked=!marked;setPreview(true);updateLink()};
    traceButton.onclick=()=>{traceMode=!traceMode;marked=true;setPreview(true);updateLink()};

    function showImage(i,overview=false,updateUrl=true){
      selected=i;
      const site=images[i],grade=site.rating;
      places.value=site.id;
      $("radar-current").textContent=site["name_"+lang]+" · "+grade[lang]+" ↓";
      $("radar-current").style.color=grade.hex;
      $("radar-grade").style.setProperty("--dot",grade.hex);
      $("radar-grade").textContent=grade[lang]+" · "+grade["title_"+lang];
      const degrees=x=>Math.abs(x).toLocaleString(de?"de-DE":"en-US")+"°";
      $("radar-position").textContent=degrees(site.lat)+(site.lat<0?" S":" N")+" · "+degrees(site.lon)+t(" O"," E");
      $("radar-why").textContent=site["why_"+lang];
      prepareSegments(site.id);
      prepareTrace(site.id);
      setPreview(fmap);
      $("radar-atlas").href="VENUS-01.html#"+site.id;
      if(updateUrl&&layer==="radar")updateLink();
      $("radar-source").href=site.source;
      $("radar-source").textContent="NASA/JPL · "+(site.context||site.id)+" ↗";
      lat=overview?26:site.lat;lon=overview?14:normal(site.lon);
      flat=false;draw();
    }
    const crossPlace=$("cross-place"),crossImage=$("cross-image"),crossPlot=$("cross-plot");
    const crossOverlay=$("cross-overlay"),rightButton=$("cross-right"),markButton=$("cross-mark"),zoomButton=$("cross-zoom");
    let crossZoom=true,crossMarked=true,crossRight=false,threshold,controls;
    function crossVisibility(){
      const loaded=crossImage.complete&&crossImage.naturalWidth>0;
      crossOverlay.toggleAttribute("hidden",!loaded||!crossMarked);
      $("cross-error").hidden=!crossImage.complete||loaded;
    }
    crossImage.onload=crossImage.onerror=crossVisibility;
    function drawCross(){
      const site=crossings[crossIndex],{width,height,axes}=site;
      const x=site.x*width,y=site.y*height;
      // Crop in corrected pixels. Clamp at the edges instead of moving the test point.
      const w=crossZoom?Math.min(160,width):width,h=crossZoom?Math.min(160,height):height;
      const left=Math.max(0,Math.min(x-w/2,width-w)),top=Math.max(0,Math.min(y-h/2,height-h));
      crossPlot.style.aspectRatio=w+" / "+h;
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
      $("bars-explain").hidden=!site.bars;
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
        $("cross-control").textContent=t("Grün · Lernbeispiel aus Atla Regio, separat ausgewählt. Schon zwei Pixel seitlicher Versatz können den Kontrast umkehren.",
          "Green · A separately selected example from Atla Regio. A sideways shift of just two pixels can reverse the contrast.");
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
      const grade=site.rating[lang],n=site.exceed;
      const contrast=site.score>=threshold?t("Schwelle erreicht","threshold met"):t("unter der Schwelle","below threshold");
      const comparison=n?t(n+" von "+controls+" räumlich versetzten Prüfungen waren mindestens ebenso stark.",
        n+" of "+controls+" shifted tests scored at least as high."):
        t("Alle "+controls+" räumlich versetzten Prüfungen waren schwächer.","All "+controls+" shifted tests scored lower.");
      $("cross-control").textContent=grade+t(" im Linksblick · "," in the left look · ")+contrast+". "+comparison+
        t(" Kein Signifikanztest."," This is not a significance test.");
    }
    function showCross(i){
      if(i!==crossIndex)crossRight=false;
      crossIndex=i;
      const site=crossings[i],grade=site.rating;
      crossPlace.value=site.id;
      $("cross-current").textContent=site["name_"+lang]+" · "+grade[lang]+" ↓";
      $("cross-current").style.color=grade.hex;
      $("cross-grade").style.setProperty("--dot",grade.hex);
      $("cross-grade").textContent=grade[lang]+" · "+(site.bars?t("Lernbeispiel","Example"):
        site.grade==="white"?t("Offene Frage","Open question"):
        site.score>=threshold?t("Schwelle erreicht","Threshold met"):t("Vergleichsstelle","Reference point"));
      const degrees=x=>Math.abs(x).toLocaleString(lang,{maximumFractionDigits:5})+"°";
      $("cross-position").textContent=degrees(site.lat)+(site.lat<0?" S":" N")+" · "+degrees(site.lon)+t(" O"," E");
      drawCross();
      lat=site.lat;lon=normal(site.lon);flat=false;draw();
      if(location.protocol==="file:")return;
      const link=new URL(location.href);
      for(const key of ["bild","spur"])link.searchParams.delete(key);
      link.searchParams.set("kreuz",site.id);
      link.hash="kreuzungen";
      history.replaceState(history.state,"",link);
      document.querySelector(".lang").search="?kreuz="+encodeURIComponent(site.id);
    }
    crossPlace.onchange=()=>showCross(crossPlace.selectedIndex);
    $("atla-example").onclick=()=>{
      const i=crossings.findIndex(row=>row.bars);
      if(i<0)return;
      crossZoom=true;crossMarked=true;showCross(i);
      crossPlace.focus({preventScroll:true});
      $("cross-panel").scrollIntoView({block:"nearest"});
    };
    markButton.onclick=()=>{crossMarked=!crossMarked;toggle(markButton,crossMarked);crossVisibility()};
    crossPlot.onclick=zoomButton.onclick=()=>{crossZoom=!crossZoom;drawCross()};
    rightButton.onclick=()=>{crossRight=!crossRight;drawCross()};
    $("cross-current").onclick=e=>{
      if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();crossPlace.focus();$("cross-panel").scrollIntoView()}
    };

    function syncLayer(){
      const next=["#wasser","#kueste"].includes(location.hash)?"water":
        crossings.length&&["#kreuzungen","#cross-panel"].includes(location.hash)?"cross":"radar";
      if(layer!=="water"&&next==="water")({lat,lon,flat}=waterPose);
      if(layer==="water"&&next!=="water")Object.assign(waterPose,{lat,lon,flat});
      layer=next;
      refreshWater();
      const section=$("wasser");
      section.classList.toggle("radar-active",layer==="radar");
      section.classList.toggle("cross-active",layer==="cross");
      section.setAttribute("aria-labelledby",layer==="water"?"hydro-title":layer+"-title");
      for(const [name,buttons] of [["water",pins],["radar",radarPins],["cross",crossPins]]){
        const active=layer===name;
        section.querySelectorAll("[data-"+name+"]").forEach(el=>el.hidden=!active);
        $(name+"-mode").setAttribute("aria-current",String(active));
        if(!active)buttons.forEach(pin=>pin.hidden=true);
      }
      const link=new URL(location.href);
      if(layer==="cross"){
        const i=crossings.findIndex(s=>s.id===link.searchParams.get("kreuz"));
        showCross(i<0?crossIndex:i);
        return;
      }
      if(link.searchParams.has("kreuz")&&location.protocol!=="file:"){
        link.searchParams.delete("kreuz");
        history.replaceState(history.state,"",link);
      }
      document.querySelector(".lang").search="";
      if(layer==="radar")showImage(selected,selected===0,false);
      else draw();
    }
    function installPoints(name,rows,scale,buttons,choose){
      const points=rows.map(site=>({...site,rating:scale.find(g=>g.key===site.grade)}));
      if(!points.length||points.some(site=>!site.rating))throw Error("Invalid ratings: "+name);
      for(const grade of scale){
        const label=document.createElement("span");
        label.style.setProperty("--dot",grade.hex);
        label.dataset.grade=grade.key;
        if(name==="radar")label.title=grade["title_"+lang];
        label.textContent=grade[lang]+" · "+points.filter(site=>site.grade===grade.key).length;
        $(name+"-key").append(label);
      }
      points.forEach((site,i)=>{
        const pin=document.createElement("button"),grade=site.rating;
        pin.type="button";pin.className=name+"-pin";pin.hidden=true;
        pin.dataset.id=site.id;pin.dataset.grade=site.grade;
        pin.style.setProperty("--dot",grade.hex);
        pin.title=site["name_"+lang]+" · "+grade[lang];
        pin.setAttribute("aria-label",pin.title);
        pin.onclick=()=>choose(i);
        buttons.push(pin);pane.append(pin);
        $(name+"-place").add(new Option(grade[lang]+" · "+site["name_"+lang],site.id));
      });
      return points;
    }
    try{
      const [data,lines,beta,traces,checks]=await Promise.all(
        ["ratings","lines","beta-lines","beta-trace","crossings"].map(name=>
          fetch("media/radar/"+name+".json").then(r=>r.ok?r.json():{}).catch(()=>({}))));
      lineIndex={...lines,...beta};
      traceIndex=traces;
      images=installPoints("radar",data.sites,data.scale,radarPins,showImage);
      if(checks.sites?.length){
        try{
          ({threshold,controls}=checks);
          $("atla-example").hidden=!checks.example;
          const rows=checks.example?[...checks.sites,checks.example]:checks.sites;
          crossings=installPoints("cross",rows,data.scale,crossPins,showCross);
          $("cross-mode").hidden=false;
        }catch(error){console.warn("Crossing index unavailable",error)}
      }
      for(const [id,label] of [["BETA-N",t("Nord","North")],["PIA00205",t("Start","Start")],
                               ["BETA-E",t("Ost","East")],["BETA-SE",t("Südost","SE")]]){
        const i=images.findIndex(s=>s.id===id);
        if(i<0)continue;
        const b=document.createElement("button");
        b.type="button";b.dataset.id=id;b.textContent=label;
        b.onclick=()=>{traceMode=true;marked=true;showImage(i)};
        $("beta-nav").append(b);
      }
      const requested=params.get("bild");
      selected=Math.max(0,images.findIndex(s=>s.id===requested));
      places.onchange=()=>showImage(places.selectedIndex);
      document.querySelector(".layer-links").hidden=false;
      window.addEventListener("hashchange",()=>{
        if(["#radar","#kreuzungen","#cross-panel","#wasser","#kueste",""].includes(location.hash))syncLayer();
      });
      window.addEventListener("resize",()=>{if(layer!=="water")queue()});
      syncLayer();
    }catch(error){
      document.querySelector(".radar-link").href="VENUS-01.html";
      console.warn("Radar index unavailable",error);
    }
  }catch(error){
    $("move").textContent=t("Standbild · Höhenraster konnte nicht geladen werden.","Still image · elevation data unavailable.");
    console.error(error);
  }
})();

// A missing research summary must never delay or disable the globe.
(async function showScanProgress(){
  try{
    const response=await fetch("media/radar/scan-progress.json");
    if(!response.ok)return;
    const {method,percent,areaKm2,windows}=await response.json();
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
  }catch(error){console.warn("Scan coverage unavailable",error)}
})();
