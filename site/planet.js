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

(async function start(){
  const cx=$("ocean"),pane=$("projection"),slider=$("water-depth");
  const plots=[...document.querySelectorAll(".place")],pins=[...document.querySelectorAll(".pin")];
  const presets=[...document.querySelectorAll("[data-gel]")],t=(a,b)=>de?a:b;
  const normal=x=>((x+180)%360+360)%360-180, rad=Math.PI/180;
  const signed=x=>(Math.round(x)>0?"+":"")+Math.round(x)+" m";
  const fmt=new Intl.NumberFormat(de?"de-DE":"en-US",{minimumFractionDigits:1,maximumFractionDigits:1,style:"percent"});
  function toggle(e,v){e.setAttribute("aria-pressed",String(v))}
  try{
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
    const render=waterView(z);
    let lat=8,lon=-35,flat=false,chosen=-1,drag,frame,timer;
    let water=model.flood(310);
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
      $("move").textContent=(flat?t("Norden oben · 0° in der Mitte","North up · 0° at centre"):fingers)+t(" · Farben simuliert"," · Simulated colours");
      cx.setAttribute("aria-label",flat?t("Weltkarte · Norden oben","Global map · north up"):fingers);
      sites.forEach((site,i)=>{
        const a=site.lat*rad,d=(site.lon-lon)*rad,ca=Math.cos(a),sa=Math.sin(a);
        const x=flat?normal(site.lon)/180:ca*Math.sin(d);
        const y=flat?site.lat/90:sa*c-ca*s*Math.cos(d);
        const pin=pins[i];
        pin.hidden=!flat&&s*sa+c*ca*Math.cos(d)<0;
        pin.style.left=(50+x*50)+"%";
        pin.style.top=(50-y*50)+"%";
        toggle(pin,i===chosen);toggle(plots[i],i===chosen);
      });
    }
    function queue(){
      cancelAnimationFrame(frame);clearTimeout(timer);
      frame=requestAnimationFrame(()=>draw(true));
      timer=setTimeout(()=>{cancelAnimationFrame(frame);draw()},140);
    }
    function change(quick=false){
      water=model.flood(Number(slider.value));
      $("depth").value=water.gel+" m";
      $("fraction").textContent=fmt.format(water.wet);
      $("level").textContent=water.level===null?"—":signed(water.level);
      presets.forEach(x=>toggle(x,Number(x.dataset.gel)===water.gel));
      plots.forEach((el,i)=>{
        const r=sites[i],b=el.querySelector("b");
        paint(el.querySelector("canvas"),144,96,r.lat,r.lon,"local");
        b.textContent=water.level===null?t("trocken","dry"):signed(r.alt-water.level);
        b.classList.toggle("below",water.level!==null&&r.alt<water.level);
      });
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
    $("default-view").onclick=()=>{slider.value=310;centre(-1);change()};
    slider.value=310;slider.disabled=false;
    slider.oninput=()=>change(true);
    function rotate(a,b){
      lat=Math.max(-90,Math.min(90,a));lon=normal(b);chosen=-1;queue();
    }
    cx.onkeydown=e=>{
      if(e.key==="Home"){e.preventDefault();centre(-1);return}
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
    change();
    $("still").hidden=true;cx.hidden=false;
    document.querySelector(".switcher").hidden=false;
  }catch(error){
    $("move").textContent=t("Standbild · Höhenraster konnte nicht geladen werden.","Still image · elevation data unavailable.");
    console.error(error);
  }
})();
