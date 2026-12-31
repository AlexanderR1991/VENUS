// A and B label the same ends of the same transect in both images. Never mirror the terrain.
export function reader(data, {t,el,side,lang,repo}) {
  if(data.schema!=="venus-echo-1") throw Error("Unknown radar reading");
  const groups=Object.keys(data.groups);
  const title={
    paired:t("Lokale Kante in beiden Blicken","Local edge in both looks"),
    local:t("Lokal auffällige Kante","Locally distinct edge"),
    open:t("Zuordnung offen","Inconclusive"),
    terrain:t("Gelände als Vergleich","Terrain comparison"),
    flow:t("Fließform oder vulkanisches Gelände möglich","Possible flow or volcanic terrain"),
    strip:t("Bildnaht oder Datenlücke möglich","Possible seam or gap"),
    reference:t("Gesondert gewähltes Detail","Separate reference detail"),
    background:t("Umfeld ohne Sichtmarke","Scene without a visual marker")
  };
  const names={
    field:t("Mitte des Vierecks","Centre of the quadrilateral"),
    span:t("Mitte der markierten Diagonale","Midpoint of the marked diagonal"),
    dots:t("Mitte der neun Punkte","Centre of the nine points"),
    mark:t("Erste Sichtmarke","First visual marker"),
    maxwell:t("Kleine Dreieckskante in A3","Small triangle edge in A3"),
    centre:t("Bildmitte als Vergleich","Image centre as a control")
  };
  const number=n=>n.toLocaleString(lang,{maximumFractionDigits:1});
  const svg=(tag,attrs,text)=>{
    const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attrs)) node.setAttribute(k,v);
    if(text!=null) node.textContent=text;
    return node;
  };
  function tile(r,d){
    const block=el("div","echo-tile");
    const [h,w]=r.shape.map(z=>z*.075);
    const [x,y]=d.point.map(z=>(z+.5)*.075);
    const view=svg("svg",{viewBox:"-6 -6 12 12",role:"img","aria-label":side(r)+" · 12 × 12 km"});
    view.append(svg("image",{href:r.image,x:-x,y:-y,width:w,height:h,preserveAspectRatio:"none"}));
    const axis=svg("g",{transform:"rotate("+d.echo.angle+")"});
    axis.append(svg("path",{d:"M-5.625 0H5.625",stroke:"#fff","stroke-width":.07,"stroke-dasharray":".22 .18"}),
      svg("path",{d:"M-1.8 0H1.8",stroke:"#ffc165","stroke-width":.11}),
      svg("path",{d:"M0 -2.4V2.4",stroke:"#86ecff","stroke-width":.1}));
    const rad=d.echo.angle*Math.PI/180;
    for(const z of [-1,1]){
      const cx=-3.1*z*Math.sin(rad), cy=3.1*z*Math.cos(rad);
      axis.append(svg("circle",{cx:0,cy:d.echo.width*z/2,r:.16,fill:"#061820",stroke:"#86ecff","stroke-width":.08}));
      view.append(svg("circle",{cx,cy,r:.53,fill:"#061820"}),
        svg("text",{x:cx,y:cy+.24,"font-size":.68,"text-anchor":"middle",fill:"#fff"},z<0?"A":"B"));
    }
    view.append(axis);
    view.append(svg("rect",{x:-5.8,y:4.6,width:2.7,height:1.2,rx:.1,fill:"#071019",opacity:.88}),
      svg("path",{d:"M-5.45 5.34v.2h2v-.2",stroke:"#fff","stroke-width":.07,fill:"none"}),
      svg("text",{x:-4.45,y:5.2,"font-size":.54,"text-anchor":"middle",fill:"#fff"},"2 km"));
    block.append(view,el("span","meta",side(r)));
    return block;
  }
  function chart(r,peer,e){
    const svgPlot=svg("svg",{viewBox:"0 0 320 88",role:"img",
      "aria-label":t("Relative Echohelligkeit im Querschnitt A–B","Relative echo brightness along A–B")});
    for(const y of [6,38,70]) svgPlot.append(svg("path",{d:"M8 "+y+"H312",stroke:"#33444f"}));
    for(const [i,s] of [[0,"A"],[8,t("Mitte","Centre")],[16,"B"]]){
      svgPlot.append(svg("text",{x:8+i*19,y:84,fill:"#ccdae2","text-anchor":"middle","font-size":11},s));
    }
    for(const [index,line] of [e.here,e.other].entries()){
      if(!line) continue;
      const path=line.profile.map((v,i,a)=>v==null?"":(a[i-1]==null?"M":"L")+(8+19*i)+" "+(70-64*v/255)).join(" ");
      svgPlot.append(svg("path",{d:path,stroke:index?"#ffc165":"#86ecff",fill:"none",
        "stroke-width":2,"stroke-dasharray":index?"4 3":"none"}));
    }
    const block=el("div","echo-chart");
    block.append(svgPlot,el("div","meta",side(r)+t(" · durchgezogen"," · solid")+
      (e.other && peer?" / "+side(peer)+t(" · gestrichelt"," · dashed"):"")));
    return block;
  }
  function panel(r,peer,open){
    const d=data.rows[r.id], region=data.regions[r.window];
    if(!d||!region) return null;
    const box=el("details","echo-reading"), e=d.echo;
    box.open=open;
    const p=(s,cls="")=>box.append(el("p",cls,s));
    box.append(el("summary","",t("Was sieht das Radar?","What does the radar see?")+" · "+title[d.group]));
    p(t("Magellan sendet einen Radarimpuls schräg auf den Boden. Wo viel davon zur Sonde zurückkommt, wird das Bild hell. Stell dir einen Graben vor. Beim Blick von der anderen Seite kann die gegenüberliegende Flanke hell werden. Auch rauer Boden kann ein starkes Echo liefern.",
        "Magellan sends a radar pulse obliquely towards the surface. Where more energy returns to the spacecraft, the image looks brighter. Imagine a trough. Viewed from the other side, its opposite wall can light up. Rough ground can also give a strong echo."));
    p(names[d.source]+" · "+r.shape.slice().reverse().map(n=>number(n*.075)).join(" × ")+t(" km im Gesamtbild"," km in the full image"),"meta");
    if(e){
      if(d.source==="field") p(t("Der Querschnitt verläuft durch die Feldmitte. Die vier Seiten sind weiter unten einzeln geprüft.",
        "The cross-section passes through the field centre. The four sides are tested separately below."));
      if(d.source==="dots") p(t("Der Querschnitt prüft den Hintergrund der Punktgruppe. Im Abstand der Punkte steckt eine eigene Frage.",
        "The cross-section tests the background of the dot group. The spacing of the dots is a separate question."));
      const tiles=el("div","echo-tiles");
      tiles.append(tile(r,d));
      if(e.other&&peer) tiles.append(tile(peer,d));
      box.append(tiles);
      p(t("Je 12 × 12 km. Die orange Linie folgt dem stärksten Helligkeitsunterschied am Prüfpunkt über 3,6 km. Die Striche verlängern die Prüfrichtung. Zwischen den Kreisen liegen ",
          "Each view spans 12 × 12 km. The orange line follows the strongest brightness contrast at the test point over 3.6 km. Dashes extend the test direction. The circles are ")+
          number(e.width)+t(" km."," km apart."));
      box.append(chart(r,peer,e));
      p(t("A–B · 4,8 km. Die Kurve zeigt, wie hell das Radarecho im Bild erscheint. Eine Spitze ist keine Höhenmessung.",
          "A–B · 4.8 km. The curve shows relative image brightness. A peak does not measure elevation."),"meta");
      p({
        missing:t("Für diesen Querschnitt fehlt ein auswertbarer Gegenblick. Eine helle Flanke allein lässt Hang und Graben offen.",
                  "No usable opposite look here. One bright flank alone cannot distinguish a slope from a trough."),
        weak:t("Die Helligkeitsstufe zeigt sich nur schwach oder in einem Blick. Der Querschnitt bleibt mehrdeutig.",
               "The contrast is weak or only consistent in one look. The cross-section remains ambiguous."),
        swap:t("Die hellere Seite wechselt im Gegenblick. Das passt zu Flanken, die der Radarstrahl aus verschiedenen Richtungen trifft.",
               "The brighter side switches in the opposite look. This is consistent with slopes facing different radar directions."),
        same:t("Dieselbe Seite bleibt in beiden Blicken heller. Ein Wechsel der Bodenrauheit kann diesen Kontrast erzeugen.",
               "The same side stays brighter in both looks. A change in surface roughness can produce this contrast.")
      }[e.relation]);
      if(r.id==="d69b1071141008e5" && e.relation==="swap"){
        p(t("Schau auf den hellen Bogen am Rand des Fächers. Im Linksblick ist der Kreis Richtung A heller, im Rechtsblick der Richtung B. Auch im 1:1-Ausschnitt wechselt die helle Seite.",
            "Look at the bright arc along the fan. In the left look the circle towards A marks brighter ground. In the right look the circle towards B does. The bright side also switches in the native-scale crop."));
      }
      const tails=e.here.tails;
      p((!e.here.sign?t("Die Stufe trägt nicht über den mittleren Abschnitt.","The step is inconsistent in the central segment."):
          tails.includes(true)?t("Der Kontrast setzt sich in mindestens einem Nachbarabschnitt fort.","The contrast continues in at least one adjacent segment."):
          tails.includes(null)?t("Die Fortsetzung ist nur teilweise prüfbar.","Continuation is only partly testable."):
          t("Kein Nachbarabschnitt zeigt die Stufe durchgehend genug. Das Ende bleibt unsicher.","Neither adjacent segment passes the test. The endpoint remains uncertain."))+
        (e.n?" "+t("Stärker als ","Stronger than ")+e.wins+t(" von "," of ")+e.n+t(" versetzten Proben."," shifted controls."):""));
      if(d.fine[0]!=null && e.here.sign){
        p((d.fine[0]===e.here.sign?t("Die hellere Seite bleibt im 1:1-Ausschnitt gleich.","The same side stays brighter in the native-scale crop."):
          t("Der 1:1-Ausschnitt trägt diese Stufe nicht gleich deutlich.","The native-scale crop does not reproduce this contrast step."))+
          t(" Gleiche Aufnahme, anderer Maßstab."," Same image, different scale."),"meta");
      }
    }else p(t("Die Daten decken den Prüfpunkt oder seine Umgebung nicht vollständig ab.","The test point or its surroundings lack coverage."));
    if(d.edges){
      const labels=t(["Oben","Rechts","Unten","Links"],["Top","Right","Bottom","Left"]);
      p(t("Wie viel der vier Strecken zeigt ein helles Band zwischen zwei dunkleren Seiten?",
          "How much of each chord shows a bright band between darker sides?"));
      const list=el("div","echo-edges");
      for(const [i,s] of d.edges.entries()){
        const cell=el("div");
        cell.append(el("span","meta",labels[i]+" · "+number(s.km)+" km"),
          el("strong","",s.percent==null?"—":s.percent+" %"));
        const pct=v=>v==null?"—":v+" %";
        cell.append(el("p","meta",t("Davor ","Before ")+pct(s.before)),
                    el("p","meta",t("Danach ","After ")+pct(s.after)));
        list.append(cell);
      }
      box.append(list);
      if(r.id==="7c262083c1af71c7") p(t("Endet das Band an der Ecke? Wir folgen dem Umriss von oben links im Uhrzeigersinn und prüfen jeweils 2,4 km vor und nach jeder Seite. Rechts ist der helle Streifen auf beiden Verlängerungen häufiger als auf der Seite selbst. Unten setzt er sich über die linke Ecke hinaus fort.",
          "Does the band end at the corner? Starting at the upper left and moving clockwise, we test 2.4 km before and after each side. The right edge shows the bright band less often than either extension. The lower band continues past the left corner."));
      p(t("Die Messlinien sind gerade. Ein gebogener Steg kann aus ihnen herauslaufen. Die Prozentwerte messen Bildkontrast.",
          "The chords are straight. A curved ridge can leave the line. Percentages describe image contrast."),"meta");
    }
    const b=d.box;
    p((b.fields ? t("Im 28,8-km-Feld mit wiederkehrenden Richtungen. ","Inside a 28.8 km field of repeating directions. "):
      t("Am Prüfpunkt liegt kein stabiles Richtungsfeld. ","No stable directional field covers the test point. "))+
      (b.distance==null?"":t("Abstand zum nächsten Texturschwerpunkt dieser Felder ","Distance to the nearest texture focus of these fields ")+number(b.distance)+" km.")+
      (b.reverse==null?"":t(" Bestes Feld im Gegenblick "," Best field in the opposite look ")+b.reverse+"/9."));
    if(d.near){
      box.append(el("h3","",t("Gelände um den Prüfpunkt","Terrain around the test point")));
      const grid=el("div","echo-heights");
      const valid=d.near.filter(z=>z!=null);
      const lo=Math.min(...valid), span=Math.max(1,Math.max(...valid)-lo);
      p(t("45 × 45 km · Norden oben · Medianhöhe je 15-km-Feld in Metern. Die Markierung liegt in der Mitte.",
        "45 × 45 km · North up · Median elevation per 15 km square in metres. The test point is at the centre."),"meta");
      d.near.forEach((v,i)=>{
        const cell=el("span",i===4?"echo-centre":"",v==null?"—":number(v));
        if(v!=null) cell.style.backgroundColor="hsl(202 38% "+(12+21*(v-lo)/span)+"%)";
        grid.append(cell);
      });
      box.append(grid);
      p(t("Das Höhenraster hat etwa 4,64 km Zeilenabstand. Die Messungen mitteln über größere Flächen. Heller bedeutet hier höher. Im Radarbild bedeutet heller ein stärkeres Echo.",
        "Elevation rows are about 4.64 km apart. Each measurement averages a larger area. Lighter cells here mean higher terrain. In the radar image they mean a stronger echo."),"meta");
    }
    if(region.n){
      box.append(el("h3","",t("Relief der ganzen Aufnahme","Relief across the full scene")));
      p(number(region.low)+" – "+number(region.high)+" m · "+region.n+"/"+region.cells+t(" Höhenzellen"," elevation cells"));
      p(t("West → Ost · Median je Spalte in m","West → east · median per column in m")+" · "+
        region.east.map(v=>v==null?"—":number(v)).join(" / "),"meta");
      p(t("Die Höhenzellen liegen in Nord-Süd-Richtung rund 18,6 km auseinander. Das zeigt das regionale Gefälle. Die Tiefe einzelner Rinnen bleibt offen.",
          "Elevation samples are about 18.6 km apart north to south. They describe the regional slope. Individual trough depths remain unresolved."));
    }
    if(d.group==="flow") p(t("Zur Prüfung von Aktivität bräuchten wir zeitlich getrennte, vergleichbare Aufnahmen. Das Radar misst hier keine Temperatur.",
       "Testing activity requires comparable observations at different times. This radar image does not measure temperature."));
    const a=el("a","atlas-link",t("Messung und Grenzen ↗","Method and limits ↗"));
    a.href=repo+"research/review/radar-reading.md";
    box.append(a);
    return box;
  }
  const rank=r=>data.rows[r.id]?groups.indexOf(data.rows[r.id].group):groups.length;
  return {panel,rank,label:r=>title[data.rows[r.id]?.group]};
}
