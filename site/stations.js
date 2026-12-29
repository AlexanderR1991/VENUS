import {vatViewer} from './zawyet.js'
import {forms} from './plateau-data.js'
import {difference,volume} from './plateau.js'

const en=document.documentElement.lang==='en'
const t=(de,english)=>en?english:de
const root='https://github.com/AlexanderR1991/'
const src=root+'VENUS/blob/main/research/'
const vera='https://alexanderr1991.github.io/Vera/'+t('de','en')+'/open-source-forschung/archaeologie/'
const hans=t('jelitto.html','jelitto-en.html')
const study=(file,title)=>[src+'plateau/'+file+'.md',title]
const measurements=[src+'giza.md',t('Die Rechnung','Calculation')]
const limits=study('README',t('Modell und Daten','Model and data'))
const numbers=(n,d=2)=>n.toLocaleString(t('de','en'),{minimumFractionDigits:d,maximumFractionDigits:d})
const terra=[root+'TERRA/blob/main/research/gizeh-01.md',t('Versuch in TERRA','TERRA experiment')]
const pyramid=study('form',t('π, φ und die Neigung','π, φ and slope'))
const jelitto=[hans+'#probe',t('Jelittos Zahlen','Jelitto’s figures')]
const dm=i=>(difference(i)>0?'+':'')+numbers(difference(i),3)+' %'
const plates=t(['Cheops','Chephren','Mykerinos'],['Khufu','Khafre','Menkaure'])
const world=t(['Erde','Venus','Merkur'],['Earth','Venus','Mercury'])

export const chapters={
  gizeh:{
    label:t('Plateau von Gizeh · Idealformen','Giza plateau · Ideal forms'),
    kind:t('GIZA 07 · Vermessung','GIZA 07 · Survey'),
    title:t('Zwei fast gleiche Schritte','Two almost equal steps'),
    text:t('Von Cheops zu Chephren sind es 2,114 Cheops-Seiten. Von dort zu Mykerinos sind es 2,109 Chephren-Seiten. War dieser Rhythmus beabsichtigt?',
      'From Khufu to Khafre it takes 2.114 Khufu base lengths. From there to Menkaure it takes 2.109 Khafre base lengths. Was that rhythm deliberate?'),
    note:t('Unterschied · 0,224 %','Difference · 0.224%'),
    links:[['#gizeh/spiegel',t('Spiegelprobe','Mirror test')],measurements,['#form',t('Warum diese Form?','Why a pyramid?')],['#planeten',t('Jelittos Idee','Jelitto’s idea')]]
  },
  nil:{
    label:t('Nil heute · Höhen × 20','Nile today · Heights × 20'),
    kind:t('Nildelta · Geografie','Nile Delta · Geography'),
    title:t('Wo floss der Nil?','Where did the Nile flow?'),
    text:t('Gizeh und Zawyet liegen südlich des Deltas. Sedimente deuten darauf hin, dass zur Bauzeit ein schiffbarer Nilarm näher an Gizeh verlief. Die Karte zeigt die heutigen Hauptarme.',
      'Giza and Zawyet lie south of the delta. Sediments suggest a navigable branch ran closer to Giza during construction. The map shows the main branches today.'),
    links:[study('nil',t('Alte Wasserwege','Ancient waterways')),['#zawyet/vessel',t('Zur Granitwanne','Visit the vat')]]
  },
  zawyet:{
    label:t('Zawyet el-Aryan · Schnitt','Zawyet el-Aryan · Section'),
    kind:t('Grabung · 1905','Excavation · 1905'),
    title:t('Ein Oval im Boden','An oval in the floor'),
    text:t('21 Meter unter dem Grubenrand fand Alessandro Barsanti eine Wanne aus Rosengranit. Der Deckel war mit Gips versiegelt. Darunter fand er nur eine dunkle Spur.',
      'Alessandro Barsanti found a pink granite vat 21 metres below the rim of the pit. Its lid was sealed with plaster. Inside he saw only a dark mark.'),
    action:['#zawyet/vessel',t('Zur Wanne →','Inspect the vat →')],
    links:[[vatViewer(en),t('Grube vermessen','Measure the pit')],study('wanne',t('Grabungsbericht und Maße','Report and dimensions')),['#nil',t('Lage am Nil','Location on the Nile')]]
  },
  cheops:{
    label:t('Cheops · Messpunkte und Schnitt','Khufu · Survey points and section'),
    kind:t('GIZA · Innenräume','GIZA · Interior'),
    title:t('Vom Gang zur Kammer','From passage to chamber'),
    text:t('Petrie vermaß die Gänge im 19. Jahrhundert. Über dem Eingang zeigt die Messung mit kosmischen Teilchen einen weiteren, rund neun Meter langen Korridor.',
      'Petrie measured the passages in the 19th century. Above the entrance, measurements using cosmic particles reveal another corridor about nine metres long.'),
    links:[study('cheops',t('Schnitt und Quellen','Section and sources')),[vera+'#sternprobe',t('Sternprobe','Star test')],[vera+'#human-computer','The Human Computer']]
  },
  form:{
    label:t('Cheops · Modellversuch','Khufu · Model experiment'),
    kind:t('Geometrie · 1 − f³','Geometry · 1 − f³'),
    title:t('Was bleibt ohne Spitze?','What survives the loss of the tip?'),
    text:t('Nimm oben einen Anteil f der Höhe weg. Das fehlende Stück ist selbst eine Pyramide. Sein Volumen schrumpft mit der dritten Potenz.',
      'Remove a fraction f of the height from the top. The missing piece is itself a pyramid. Its volume scales with the cube of f.'),
    links:[pyramid,[src+'plateau/form.md#wiederholung',t('Fraktale?','Fractals?')],['#terra',t('Im Satellitenbild','Satellite view')]]
  },
  planeten:{
    label:t('Jelittos Zuordnung · Radien im Verhältnis','Jelitto’s pairing · Relative radii'),
    kind:t('Hypothese · GIZA 07 × NASA','Hypothesis · GIZA 07 × NASA'),
    title:t('Erde und Venus in Stein?','Earth and Venus in stone?'),
    text:t('Wie ähnlich sind die Volumenverhältnisse? Wir testen Jelittos Idee mit den Maßen dieses Modells. Dieselbe Regel für Merkur liefert eine viel größere Abweichung.',
      'How close are the volume ratios? We test Jelitto’s idea with the dimensions in this model. Applying the same rule to Mercury gives a much larger mismatch.'),
    note:'V = a²h / 3  ·  V = 4πr³ / 3\nVenus '+dm(1)+'  ·  '+world[2]+' '+dm(2),
    links:[limits,jelitto,[hans,t('Für Hans','For Hans')]]
  },
  terra:{
    label:t('TERRA · SRTM · Höhen × 1','TERRA · SRTM · Heights × 1'),
    kind:t('Gizeh · Höhenraster','Giza · Elevation grid'),
    title:t('Was sieht der Satellit?','What can the satellite see?'),
    text:t('Wir suchen vom lokalen Hochpunkt den flachsten Ausweg. Bei Cheops verliert man mindestens 42 m, an zwei weiteren Stellen nur 5 und 6 m. Das ist der Höhenverlust im Raster.',
      'We seek the route out from a local high point with the smallest drop. At Khufu the minimum is 42 m. Two other spots drop just 5 and 6 m. These are grid values.'),
    links:[terra,['#gizeh',t('Mit Pyramiden','With pyramids')],[t('suche','search')+'.html#radar',t('Weiter zur Venus','On to Venus')]]
  }
}

export function detail(mode,pin) {
  const page=chapters[mode]
  if(pin?.id==='spiegel') return {
    title:t('Links oder rechts?','Left or right?'),
    text:t('Von Cheops über Chephren führt ein Knick um 11,46° nach links zu Mykerinos. Das türkise Quadrat zeigt den Spiegelort rechts. Im Radarbild von Alpha Regio war die Kante dort stärker als am vorhergesagten Ort.',
      'From Khufu via Khafre, a left turn of 11.46° leads to Menkaure. The cyan square marks the mirror position to the right. In the Alpha Regio radar image, the mirror edge scored higher than the predicted one.'),
    note:t('Vorhersage 0,110 · Spiegel 0,297','Prediction 0.110 · Mirror 0.297'),links:[measurements,['#gizeh',t('Zum Plateau','Plateau')]]
  }
  if(!pin) return page
  if(pin.text) return {...pin,links:[[pin.source,pin.sourceLabel],...(mode==='zawyet' && pin.id==='vessel'?
    [[vatViewer(en)+'#wanne',t('Wanne vermessen','Measure the vat')],['https://commons.wikimedia.org/wiki/File:Photo-cuve-grande-excavation.jpg',t('Grabungsfoto','Excavation photo')]]:[])]}
  if(mode==='terra') return {title:pin.label, text:t('Vom höchsten Rasterpunkt im Umkreis von 110 m bis mindestens 300 m vom Marker entfernt. Die Zahl misst den kleinsten nötigen Abstieg. Die ursprüngliche Höhe bleibt offen.',
    'Start at the highest sample within 110 m and travel at least 300 m from the marker. The value is the smallest necessary drop. Original height remains unknown.'),links:[terra]}
  const i=pin.index,p=forms[i]
  if(mode==='planeten') {
    const subject=i||1
    return {title:plates[i]+' · '+world[i],text:i===2?t('Jelitto verglich bei Merkur Seitenlängen und sonnenfernste Bahnpunkte. Wir behalten zur Kontrolle den Volumenvergleich bei.',
        'For Mercury, Jelitto compared base lengths with orbital distances at aphelion. Our control keeps the volume rule.') :
      t('Wir teilen das Volumen von Cheops durch das von Chephren und vergleichen den Quotienten mit dem von Erde und Venus. Die Kugeln zeigen nur die Größenverhältnisse.',
        'We divide Khufu’s volume by Khafre’s and compare this with Earth divided by Venus. The spheres show relative size only.'),
      note:plates[0]+' / '+plates[subject]+' ≈ '+numbers(volume(forms[0])/volume(forms[subject]),5)+'\nΔ '+dm(subject),
      links:[limits,jelitto]}
  }
  return {title:pin.label,text:[
    t('Aus derselben Flankenneigung folgen zwei Näherungen. Umfang durch doppelte Höhe ergibt 3,14017 ≈ π. Die Seitenhöhe durch die halbe Grundseite ergibt 1,61945 ≈ φ.',
      'One slope gives two approximations. Perimeter over twice the height gives 3.14017 ≈ π. Slant height over half the base gives 1.61945 ≈ φ.'),
    t('Chephren ist die kleinere der beiden großen Pyramiden. Doch ihre Basis liegt rund zehn Meter höher. Ihre rekonstruierte Spitze überragt Cheops um etwa sieben Meter.',
      'Khafre is the smaller of the two great pyramids. Its base sits about ten metres higher, so its reconstructed apex rises about seven metres above Khufu’s.'),
    t('Drehe die Richtung von Cheops nach Chephren um 11,46° nach links. Nach 93,24 % der ersten Strecke erreichst du die Mitte der dritten Pyramide. Diesen Ort suchen wir im Radarbild.',
      'Turn 11.46° left from the Khufu–Khafre direction and walk 93.24% of the first distance. This locates the third centre, our prediction for the radar test.')][i],
    note:t('Seite ','Base ')+numbers(p.side)+' m · '+t('Höhe ','Height ')+numbers(p.height)+' m',
    action:i===0?['#cheops',t('Ins Innere →','Go inside →')]:null,links:i===0?[pyramid]:[measurements,limits]}
}
