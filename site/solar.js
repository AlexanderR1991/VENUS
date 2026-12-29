/* Solar evolution and an explicitly hypothetical retreat of the seas.
   No temperature, biosphere or water-loss rate is inferred from insolation. */
(function(){
  "use strict";
  const get=id=>document.getElementById("solar-"+id);
  const slider=get("time"), play=get("play"), sun=get("sun"), venus=get("venus");
  const tr=(a,b)=>de?a:b, locale=tr("de-DE","en-US");
  const number=new Intl.NumberFormat(locale,{maximumFractionDigits:2});
  const percent=new Intl.NumberFormat(locale,{style:"percent",maximumFractionDigits:1});

  // BP2000, Tables 1–2. Solar age (Gyr), R/R_now and L/L_now.
  // The model is calibrated to unity at 4.57 Gyr.
  const track=[
    [1.4,.910,.786],[1.6,.915,.797],[1.8,.920,.808],[2.0,.924,.820],
    [2.2,.929,.831],[2.4,.934,.844],[2.6,.940,.856],[2.8,.945,.869],
    [3.0,.951,.882],[3.2,.956,.896],[3.4,.962,.910],[3.6,.968,.924],
    [3.8,.974,.939],[4.0,.981,.954],[4.2,.987,.970],[4.4,.994,.986],[4.57,1,1]
  ];
  function solarAt(ago){
    const age=4.57-ago;
    const i=track.findIndex(row=>row[0]>=age);
    const a=track[i-1], b=track[i], t=(age-a[0])/(b[0]-a[0]);
    const radius=a[1]+(b[1]-a[1])*t, light=a[2]+(b[2]-a[2])*t;
    return {radius,light,flux:1361*light/.72333566**2};
  }

  // Draw a fixed crop of the photosphere once. CSS scales it around the
  // off-screen centre, with a stationary outline at the present radius.
  function drawStar(){
    const ctx=sun.getContext("2d"), n=sun.width, R=n*1.3, cx=-n*47/60;
    const height=sun.height, pixels=ctx.createImageData(n,height), rgb=pixels.data;
    let seed=471;
    function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
    const sky=get("sky").getContext("2d");
    for(let i=0;i<420;i++){
      const radius=.45+random()**5*1.35;
      sky.fillStyle="rgba(222,239,255,"+(.1+.58*random())+")";
      sky.beginPath();
      sky.arc(random()*sky.canvas.width,random()*sky.canvas.height,radius,0,Math.PI*2);
      sky.fill();
    }
    const noise=Float32Array.from({length:65536},random);
    function grain(x,y){
      const a=Math.floor(x),b=Math.floor(y),k=(a+b*256)&65535;
      const u=x-a,v=y-b;
      return (1-v)*((1-u)*noise[k]+u*noise[(k+1)&65535])+
        v*((1-u)*noise[(k+256)&65535]+u*noise[(k+257)&65535])-.5;
    }
    for(let y=0;y<height;y++)for(let x=0;x<n;x++){
      const i=4*(y*n+x),d=Math.hypot(x-cx,y-height/2)-R;
      if(d<0){
        const depth=Math.sqrt(-d/R);
        const a=grain(80*depth,y/35), b=grain(320*depth+5*a,y/9+2*a);
        const c=grain(1150*depth+4*b,y/2.5),p=a*.6+b*.65+c*.65+(random()-.5)*.4;
        rgb[i]=255+30*p;
        rgb[i+1]=105+215*depth+100*p;
        rgb[i+2]=21+95*depth+66*p;
        rgb[i+3]=255;
      }else{
        const ray=grain(d/65,(y-height/2)*R/(R+d)/5)+.6*grain(d/18,y/2);
        rgb[i]=255;rgb[i+1]=91+100*Math.exp(-d/9);rgb[i+2]=32;
        rgb[i+3]=(1+.65*ray)*(168*Math.exp(-d/8)+82*Math.exp(-d/70)+28*Math.exp(-d/190));
      }
    }
    ctx.putImageData(pixels,0,0);
    ctx.globalCompositeOperation="lighter";
    ctx.translate(cx,height/2);
    for(const [angle,h] of [[-.24,25],[-.129,48],[.055,19],[.21,39],[.29,12]]){
      ctx.save();ctx.rotate(angle);
      for(let j=0;j<90;j++){
        const a=h*(.4+random()*.8),b=h*(random()-.5);
        ctx.beginPath();ctx.moveTo(R-2,b*.25-h*.6);
        ctx.bezierCurveTo(R+a,b-h,R+a*1.4,b+h*1.4,R-2,h*.6+b*.3);
        ctx.strokeStyle="rgba(255,111,42,.038)";ctx.stroke();
      }
      ctx.restore();
    }
  }

  // Orthographic view of today's relief. Cache the projection, local gradient,
  // incidence and glint so that scrubbing only has to recolour the surface.
  function makeDisc(z){
    const ctx=venus.getContext("2d"), n=venus.width, size=n*n;
    const pixels=ctx.createImageData(n,n),rgb=pixels.data;
    const height=new Int16Array(size), shadow=new Float32Array(size), hill=new Float32Array(size);
    const rim=new Float32Array(size),shine=new Float32Array(size);
    const W=2048,H=1024,rad=Math.PI/180,lon=150*rad,lat=19*rad;
    const c=Math.cos(lat),s=Math.sin(lat),missing=-32768;
    const clamp=x=>Math.max(0,Math.min(1,x));
    for(let j=0;j<n;j++)for(let i=0;i<n;i++){
      const k=j*n+i,u=(i+.5)*2/n-1,v=1-(j+.5)*2/n;
      if(u*u+v*v>=1)continue;
      const d=Math.sqrt(1-u*u-v*v),a=Math.asin(v*c+d*s),b=lon+Math.atan2(u,d*c-v*s);
      const x=Math.floor(W*(1.5+b/(2*Math.PI)))%W;
      const y=Math.min(H-1,Math.floor(H*(.5-a/Math.PI))),p=W*y+x;
      const el=height[k]=z[p];
      rgb[k*4+3]=255;
      if(el===missing){
        const grey=(((x+y)>>3)&1)?54:43;
        rgb[k*4]=grey;rgb[k*4+1]=grey+1;rgb[k*4+2]=grey+13;continue;
      }
      const left=z[p+(x===0?W-1:-1)],right=z[p+(x===W-1?1-W:-1)];
      const slope=(right===missing?el:right)-(left===missing?el:left);
      hill[k]=.56+.86*clamp(.5+slope/800);
      shadow[k]=.085+1.07*Math.pow(Math.max(0,d*.64-u*.76+v*.09),.72);
      rim[k]=(1-d)**3*(.25+shadow[k]);
      shine[k]=95*Math.max(0,d*.905-u*.422+v*.035)**52;
    }
    return function draw(level,remaining){
      for(let k=0;k<size;k++){
        const i=k*4,h=height[k];
        if(!rgb[i+3]||h===missing)continue;
        const light=shadow[k],edge=rim[k];
        let r,g,b;
        if(level!==null&&h<level){
          const shallows=1/(1+(level-h)/250),glint=shine[k];
          r=(5+35*shallows**3)*light+glint;
          g=(27+191*shallows)*light+glint;
          b=(76+151*shallows)*light+glint;
        }else{
          const high=clamp((h+1200)/4500),shade=hill[k]*light;
          // Green is a visual convention, strongest near the imagined shores.
          const green=level===null?0:remaining*clamp(1.3-(h-level)/2600);
          r=(135+122*high-114*green)*shade;
          g=(61+130*high+20*green)*shade;
          b=(25+106*high-11*green)*shade;
        }
        rgb[i]=r+edge*(224-128*remaining);
        rgb[i+1]=g+edge*(148+66*remaining);
        rgb[i+2]=b+edge*(78+179*remaining);
      }
      ctx.putImageData(pixels,0,0);
    };
  }

  async function start(){
    const {z,model}=await venusTerrain;
    const paint=makeDisc(z);
    drawStar();
    let frame=0,begin=0,drawFrame=0;
    const max=Number(slider.max);
    function show(){
      const step=Number(slider.value), ago=(max-step)/100;
      const {radius,light,flux}=solarAt(ago);
      // Chosen narrative curve in metres of liquid water, independent of BP2000.
      const remaining=1-step/max;
      const water=model.flood(310*remaining**2);
      const time=ago===0?tr("Heute","Today"):ago<1
        ?tr("Vor "+Math.round(ago*1000)+" Mio. Jahren",Math.round(ago*1000)+" million years ago")
        :tr("Vor "+number.format(ago)+" Mrd. Jahren",number.format(ago)+" billion years ago");
      get("date").value=time;
      get("radius").textContent=number.format(Math.round(radius*695700/100)*100)+" km";
      get("light").textContent=percent.format(light);
      get("flux").textContent=number.format(Math.round(flux))+" W/m²";
      const share=water.wet>0&&water.wet<.0005?"< "+percent.format(.001):percent.format(water.wet);
      get("wet").textContent=share;
      slider.setAttribute("aria-valuetext",time+" · "+share+tr(" Meer im Modell"," sea cover in model"));
      slider.style.setProperty("--elapsed",100*step/max+"%");
      sun.style.setProperty("--radius",radius);
      sun.style.setProperty("--brightness",Math.sqrt(light));
      venus.style.setProperty("--halo",remaining>.4?"#67d3ff31":"#f48b392f");
      cancelAnimationFrame(drawFrame);
      drawFrame=requestAnimationFrame(()=>paint(water.level,remaining));
    }
    function stop(){
      cancelAnimationFrame(frame);frame=0;
      play.removeAttribute("data-playing");
      play.title=play.querySelector("span").textContent=Number(slider.value)===max?tr("Noch einmal","Replay"):tr("Abspielen","Play");
    }
    function tick(now){
      const step=Math.min(max,Math.max(0,Math.floor((now-begin)/40)));
      if(step!==Number(slider.value)){slider.value=step;show()}
      if(step===max)stop();else frame=requestAnimationFrame(tick);
    }
    play.onclick=()=>{
      if(frame){stop();return}
      if(Number(slider.value)===max){slider.value=0;show()}
      begin=performance.now()-Number(slider.value)*40;
      play.setAttribute("data-playing","");
      play.title=play.querySelector("span").textContent="Pause";
      frame=requestAnimationFrame(tick);
    };
    slider.oninput=()=>{stop();show()};
    slider.onpointerdown=stop;
    document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
    document.getElementById("sonne").classList.remove("solar-static");
    slider.disabled=play.disabled=false;
    show();stop();
    return stop;
  }
  let ready=false,pause;
  function enable(){
    if(ready)return;
    ready=true;
    start().then(stop=>{pause=stop}).catch(()=>{
      document.getElementById("sonne").classList.add("solar-static");
      get("date").value=tr("Vor 3 Mrd. Jahren · Modell nicht geladen","3 billion years ago · Model unavailable");
    });
  }
  if("IntersectionObserver" in window){
    const observer=new IntersectionObserver(([entry])=>{
      if(entry.isIntersecting)enable();else if(pause)pause();
    },{rootMargin:"350px"});
    observer.observe(document.getElementById("sonne"));
  }else enable();
})();
