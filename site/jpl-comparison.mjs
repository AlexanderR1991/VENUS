import {scaleBar,pixelScale} from "./radar-scale.mjs";
import {mosaics} from "./midr-index.mjs";

const jpl = "https://www.jpl.nasa.gov/images/";
const pds = "https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_midr/browse/";
const east = n => ((n % 360) + 360) % 360;
const delta = n => east(n + 180) - 180;
const media = "media/radar/";
const regions = [
  // Image, reference location, publication. Only regional context, never a pixel tie.
  ["PIA00149",65,6,"https://www.jpl.nasa.gov/images/pia00149-venus-maxwell-montes-and-cleopatra-crater/"],
  ["PIA00242",1,81,"https://science.nasa.gov/photojournal/venus-ovda-regio-2/"],
  ["PIA00147",-25,4,"https://www.jpl.nasa.gov/images/pia00147-venus-false-color-image-of-alpha-regio/"],
  ["PIA00218",-1,81,"https://www.jpl.nasa.gov/images/pia00218-venus-interior-of-ovda-regio/"],
  ["PIA00084",12.3,8.3,"https://www.jpl.nasa.gov/images/pia00084-venus-eistla-region/"],
  ["PIA00106",0.9,194.5,"https://www.jpl.nasa.gov/images/pia00106-venus-3-d-perspective-view-of-maat-mons/"],
  ["PIA00472",40,331.4,"https://www.jpl.nasa.gov/images/pia00472-venus-impact-crater-jeanne/"],
  ["PIA00205",21,286.8,"https://science.nasa.gov/photojournal/venus-first-radar-test/"],
  ["PIA00083",9,76,"https://www.jpl.nasa.gov/images/pia00083-venus-adivar-crater/"],
  ["PIA00201",-9,199,"https://science.nasa.gov/photojournal/venus-volcanic-features-in-atla-region/"],
  ["PIA00249",60,324.5,"https://www.jpl.nasa.gov/images/pia00249-venus-danu-montes-and-lakshmi-planum/"],
  ["PIA00086",-26.63,339.53,jpl+"pia00086-mosaic-of-large-impact-craters/"],
  ["PIA00093",61.51,359.51,jpl+"pia00093-perspective-view-of-ishtar-terra/"],
  ["PIA00234",22.43,358.89,jpl+"pia00234-venus-3-d-perspective-view-of-gula-mons/"]
];

export const places = [
  [-11.53,342.53,"Amalasuntha"],
  [-24.54,344.1,"Carson"],
  [-26.63,339.53,"Aglaonice"],
  [22.43,358.89,"Gula Mons"],
  [61.51,359.51,"Ring · 0°"],
  [48.33,195.5,"Yablochkina"],
  [-61.18,211.45,"Morisot / Evelyn"],
  [-51.97,146.22,"Henie"],
  [-59.83,178.76,"Kahlo"],
  [-64.94,178.19,"Bogen / Arc"]
];

export function compare({lat,lon,window="",side=""}){
  if(!Number.isFinite(lat) || Math.abs(lat)>90 || !Number.isFinite(lon)) return null;
  lon=east(lon);
  const cos=Math.cos(lat*Math.PI/180);
  const eastern=lon>=60 && lon<240;
  const id=eastern?"PIA00256":"PIA00255";
  const map={
    id,src:media+"jpl/"+id+".jpg",
    url:jpl+id.toLowerCase()+"-venus-simple-cylindrical-map-of-surface-"+(eastern?"eastern":"western")+"-half/",
    x:east(lon-(eastern?52.5:240))/187.5, y:(90-lat)/180
  };
  // Prefer an existing source association. Otherwise use only nearby reference
  // points (within ~48 km on Venus) as suggestions, not claimed image bounds.
  const key=/^BETA-(N|E|SE)$/.test(window)?"PIA00205":window.split("-")[0];
  const hit=regions.find(([code])=>code===key) ||
    regions.find(([,a,b])=>Math.hypot(lat-a,delta(lon-b)*cos)<=0.45);
  let region;
  if(hit){
    const [code,,,url]=hit;
    const sub=["PIA00086","PIA00234","PIA00093"].includes(code)?"jpl/":"";
    region={id:code,url,src:media+sub+code+(code==="PIA00093"?".png":".jpg"),perspective:["PIA00106","PIA00234","PIA00093"].includes(code)};
  }
  const matches=[];
  for(const [stem,centre,offset,mode,volume,source] of mosaics){
    // Sinusoidal projection. Full frame is 8 by 7 tiles of 1024 px.
    const full=stem.startsWith("f"), scale=1408.13045/(full?1:3);
    const y=(offset-lat*scale)/7168;
    if(y<0 || y>=1) continue;
    const x=0.5+delta(lon-centre)*cos*scale/8192;
    if(x<0 || x>=1) continue;
    const url=pds+(full?"fmidr/":"cmidr/")+stem+"_brw.jpg";
    matches.push({id:stem,mode,volume,source,x,y,src:url,url,metres:full?150:450,
      preferred:mode===side.toUpperCase(),margin:Math.min(x,1-x,y,1-y)});
  }
  matches.sort((a,b)=>a.metres-b.metres || b.preferred-a.preferred || b.margin-a.margin);
  return {lat,lon,map,region,matches};
}

const node=(tag,text,cls)=>{
  const el=document.createElement(tag);
  if(text) el.textContent=text;
  if(cls) el.className=cls;
  return el;
};

function link(label,url){
  const a=node("a",label+" ↗");
  a.href=url;
  a.target="_blank";
  a.rel="noopener noreferrer";
  return a;
}

function render(body,result,t){
  const {map,region,matches,lat,lon}=result;
  const local=node("div",null,"jpl-grid");
  const coord=n=>Math.abs(n).toFixed(3).replace(".",t(",","."));
  const position=coord(lat)+"° "+(lat<0?"S":"N")+" · "+coord(lon)+"° "+t("O","E");
  const caption=node("p",position+" · "+t("Position aus Koordinaten","Position from coordinates"),"jpl-pos");
  body.replaceChildren(caption,local);
  function plate(data,title,note){
    const figure=node("figure"), view=node("div",null,"jpl-view");
    const img=node("img");
    img.alt=title+" · "+data.id;
    img.referrerPolicy="no-referrer";
    img.decoding="async";
    const line=node("figcaption");
    line.append(link(title+" · "+data.id,data.url),node("p",note));
    figure.append(view,line);
    view.append(img);
    // MIDR browse JPEGs cover 4096 samples. On cylindrical maps use the parallel
    // through the pin and state the latitude, since the horizontal scale varies.
    if(data.metres){
      view.append(scaleBar(4096*data.metres/1000));
    }else if(data===map && Math.abs(lat)<89.99){
      const parallel=187.5*Math.PI/180*6051*Math.cos(lat*Math.PI/180);
      const suffix=" · "+Math.abs(lat).toFixed(1).replace(".",t(",","."))+"° "+(lat<0?"S":"N");
      view.append(scaleBar(parallel,{suffix}));
    }else{
      img.onload=()=>pixelScale(img);
    }
    if(data.x!==undefined){
      const cross=node("span",null,"jpl-mark");
      cross.setAttribute("aria-hidden","true");
      cross.style.left=(data.x*100)+"%";
      cross.style.top=(data.y*100)+"%";
      view.append(cross);
    }
    img.onerror=()=>{
      view.replaceChildren(node("p",t("Vorschau fehlt. Quelle direkt öffnen oder ein anderes Mosaik wählen.",
        "Preview unavailable. Open the source or try another mosaic.")));
    };
    img.src=data.src;
    return figure;
  }
  if(region){
    const description=region.id==="PIA00093"?
      t("Ishtar Terra · Höhenmodell von Pioneer Venus. Nur regionaler Kontext.",
        "Ishtar Terra · Pioneer Venus elevation model. Regional context only."):
      region.perspective?t("Berechnete Schrägansicht. Die Position lässt sich hier nicht genau markieren.",
        "Simulated perspective. No precise position marker is possible here."):
      t("Aufnahme der Region. Der Ausschnitt kann abweichen.","Regional image. The field of view may differ.");
    local.append(plate(region,t("JPL · Region","JPL · Region"),description));
  }
  local.append(plate(map,t("JPL · Übersicht","JPL · Overview"),
    t("Simulierte Farben und ergänzte Lücken. Nur zur Orientierung.",
      "Simulated colours and filled gaps. For orientation only.")));
  if(!matches.length){
    body.append(node("p",t("Im lokalen Index fehlt ein Mosaik für diesen Punkt.",
      "No mosaic for this point in the local index.")),link("NASA PDS · Magellan",pds));
    return;
  }
  const controls=node("div",null,"jpl-actions"), picker=node("select");
  const button=node("button",t("Mosaik laden","Load mosaic"));
  button.type="button";
  picker.setAttribute("aria-label",t("Magellan-Mosaik auswählen","Choose a Magellan mosaic"));
  for(const item of matches){
    const option=node("option",item.id.toUpperCase()+" · "+item.mode+" · "+item.metres+" m/px");
    picker.append(option);
  }
  const source=node("p"), extra=node("div");
  extra.setAttribute("aria-live","polite");
  const pick=()=>{
    const item=matches[picker.selectedIndex];
    const percent=n=>(100*n).toFixed(1).replace(".",t(",","."))+" %";
    const pos=" · x "+percent(item.x)+" · y "+percent(item.y);
    source.replaceChildren(link("NASA PDS · JPEG",item.url),pos,
      item.source==="frame"?t(" · Näherung aus Kachelgrenzen"," · Approximate tile bounds"):"");
    extra.replaceChildren();
    button.disabled=false;
  };
  picker.onchange=pick;
  button.onclick=()=>{
    const item=matches[picker.selectedIndex];
    extra.replaceChildren(plate(item,"NASA/JPL · Magellan",
      t("Position ab der linken oberen Ecke. Die Markierung zeigt den berechneten Ort.",
        "Position from the top left. The marker shows the calculated location.")));
    button.disabled=true;
  };
  pick();
  controls.append(picker,button);
  body.append(node("strong",t("Magellan · Mosaike im NASA-Archiv","Magellan · NASA archive mosaics")),
    controls,source,node("p",t("Der Punkt liegt im berechneten Bildrahmen. Datenlücken und dieselben Radardaten sind möglich. Erst „Mosaik laden“ ruft das JPEG vom NASA-Archiv ab.",
      "The point is inside the calculated frame. There may be gaps or overlap with the original radar data. Only “Load mosaic” requests the JPEG from NASA’s archive.")),extra);
}

export function mount(anchor,t,{series=false,initial=0,onChange}={}){
  const details=node("details",null,"jpl-comparison");
  const summary=node("summary"), body=node("div",null,"jpl-body");
  details.append(summary);
  let result;
  const draw=()=>{
    body.replaceChildren();
    if(details.open && result) render(body,result,t);
  };
  function show(point){
    result=point && compare(point);
    details.hidden=!result;
    if(result && !series){
      summary.textContent=t("JPL-Vergleich","JPL comparison")+" · "+(result.region||result.map).id+
        (result.matches.length?" + "+result.matches.length+" MIDR":"");
    }
    draw();
  }
  if(series){
    details.id="jpl";
    summary.textContent=t("NASA/JPL · Zehn Vergleichsorte","NASA/JPL · Ten comparison sites");
    const choose=node("select");
    choose.setAttribute("aria-label",t("Vergleichsort","Comparison site"));
    places.forEach(([, ,name],i)=>choose.append(node("option",String(i+1).padStart(2,"0")+" · "+name)));
    choose.selectedIndex=initial?initial-1:0;
    const update=()=>{
      const [lat,lon]=places[choose.selectedIndex];
      show({lat,lon});
    };
    choose.onchange=()=>{update();onChange(choose.selectedIndex+1);};
    details.append(choose);
    update();
    details.open=!!initial;
    details.ontoggle=()=>{
      draw();
      onChange(details.open?choose.selectedIndex+1:0);
    };
  }else{
    details.hidden=true;
    details.ontoggle=draw;
  }
  details.append(body);
  anchor.after(details);
  if(series && initial) details.scrollIntoView({block:"start"});
  return show;
}
