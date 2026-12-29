// VENUS · Khufu in section. Derived from GIZA ecc25fe, see research/plateau/cheops.md.
// Metres in east/up/south order, pavement centre at zero. This is a study frame.
// Petrie §64. Only stations with three published coordinates are projected.
const stations = {
  entrance: [7.2898,16.97228,-101.854],
  descending_end: [7.27456,-29.9974,-7.7724],
  lower_north_end: [7.27202,-29.9212,1.016],
  subterranean_roof: [0.65786,-26.8224,5.1562],
  lower_south_start: [7.23646,-30.9626,9.2964],
  lower_south_end: [7.0358,-30.8102,25.7048],
  ascending_start: [7.27964,4.56946,-76.61402],
  ascending_end: [7.2898,21.65604,-41.32072],
  queen_ne: [7.8232,21.19376,-2.5908],
  queen_west_roof: [1.8288,27.39898,-0.00762],
  gallery_virtual_end: [7.22376,42.9006,1.56718],
  step_top: [7.22376,43.03014,0.01016],
  king_ne_base: [7.747,42.8879,8.39724]
}
// GIZA upper.evaluate · floor centre and paired profiles relative to it.
const centre = [2.50698, 42.99077, 11.01852]
const profiles = {
  C1E: [[[5.842,8.66766,-2.54491],[5.842,8.66766,2.63473]],[[5.842,7.75449,-2.54491],[5.842,7.90419,-2.03593],[5.842,7.93413,-1.31737],[5.842,7.81437,-0.02994],[5.842,7.78443,1.64671],[5.842,7.66467,2.63473]]],
  C2E: [[[5.8674,11.33234,-2.54491],[5.8674,11.33234,2.60479]],[[5.8674,10.47904,-2.54491],[5.8674,10.83832,-2.24551],[5.8674,10.80838,-1.01796],[5.8674,10.68862,0.83832],[5.8674,10.50898,2.09581],[5.8674,10.23952,2.60479]]],
  C3E: [[[5.9055,14.14671,-2.57485],[5.9055,14.14671,2.57485]],[[5.9055,13.05389,-2.57485],[5.9055,12.99401,-1.67665],[5.9055,12.93413,-0.2994],[5.9055,12.99401,1.28743],[5.9055,12.93413,2.63473]]],
  C4E: [[[5.6896,17.00599,-2.42515],[5.6896,17.00599,2.57485]],[[5.6896,15.68862,-2.42515],[5.6896,15.65868,-1.0479],[5.6896,15.68862,0.08982],[5.6896,15.65868,1.25749],[5.6896,15.53892,2.57485]]],
  C5E: [[[5.7658,18.98204,-2.99401],[5.7658,20.98802,0.02994],[5.7658,18.98204,3.11377]],[[5.7658,18.02395,-2.99401],[5.7658,18.23353,-2.69461],[5.7658,18.32335,-0.8982],[5.7658,18.41317,1.16766],[5.7658,18.26347,2.72455],[5.7658,18.02395,3.11377]]],
  C1W: [[[-5.842,8.68263,2.60479],[-5.842,8.68263,-2.60479]],[[-5.842,7.57485,2.60479],[-5.842,7.72455,1.79641],[-5.842,7.75449,0.80838],[-5.842,7.69461,-0.2994],[-5.842,7.78443,-1.49701],[-5.842,7.60479,-2.60479]]],
  C2W: [[[-5.8674,11.33234,2.57485],[-5.8674,11.33234,-2.57485]],[[-5.8674,10.11976,2.57485],[-5.8674,10.17964,2.03593],[-5.8674,10.2994,0.83832],[-5.8674,10.4491,-0.95808],[-5.8674,10.50898,-2.03593],[-5.8674,10.4491,-2.57485]]],
  C3W: [[[-5.9055,14.14671,2.57485],[-5.9055,14.14671,-2.45509]],[[-5.9055,13.32335,2.57485],[-5.9055,13.32335,0.8982],[-5.9055,13.29341,-0.83832],[-5.9055,13.20359,-2.42515]]],
  C4W: [[[-5.6896,16.97605,2.51497],[-5.6896,16.97605,-2.45509]],[[-5.6896,16.0479,2.51497],[-5.6896,16.0479,0.92814],[-5.6896,15.98802,-1.22754],[-5.6896,16.0479,-2.45509]]],
  C5W: [[[-5.7658,18.9521,3.14371],[-5.7658,20.98802,-0.0],[-5.7658,18.9521,-3.05389]],[[-5.7658,18.02395,3.11377],[-5.7658,18.26347,2.75449],[-5.7658,18.32335,1.31737],[-5.7658,18.41317,-0.23952],[-5.7658,18.38323,-1.61677],[-5.7658,18.35329,-2.72455],[-5.7658,18.23353,-3.05389]]]
}
// GIZA stones.chamber · Maier et al., doi:10.1038/s41598-026-54151-6 (CC BY 4.0).
// Fronts aligned by floor centres, with the original partial masks. No inferred depths.
const fronts = {
  NW1: [[-5.235,0.0,-2.6175],[-3.875,0.0,-2.6175],[-3.875,1.08,-2.6175],[-5.235,1.08,-2.6175]],
  NW2: [[-3.875,0.0,-2.6175],[-2.755,0.0,-2.6175],[-2.755,1.08,-2.6175],[-3.875,1.08,-2.6175]],
  NW3: [[-2.755,0.0,-2.6175],[-1.545,0.0,-2.6175],[-1.545,1.08,-2.6175],[-2.755,1.08,-2.6175]],
  NW4: [[-1.545,0.0,-2.6175],[0.125,0.0,-2.6175],[0.125,1.08,-2.6175],[-1.545,1.08,-2.6175]],
  NW5: [[0.125,0.0,-2.6175],[1.585,0.0,-2.6175],[1.585,1.08,-2.6175],[0.125,1.08,-2.6175]],
  NW6: [[1.585,0.0,-2.6175],[2.625,0.0,-2.6175],[2.625,0.8,-2.6175],[1.585,0.8,-2.6175]],
  NW7: [[2.625,0.0,-2.6175],[4.185,0.0,-2.6175],[4.185,0.8,-2.6175],[2.625,0.8,-2.6175]],
  NW8: [[-5.235,1.08,-2.6175],[-4.235,1.08,-2.6175],[-4.235,2.275,-2.6175],[-5.235,2.275,-2.6175]],
  NW9: [[-4.235,1.08,-2.6175],[-2.565,1.08,-2.6175],[-2.565,2.275,-2.6175],[-4.235,2.275,-2.6175]],
  NW10: [[-2.565,1.08,-2.6175],[-0.605,1.08,-2.6175],[-0.605,2.275,-2.6175],[-2.565,2.275,-2.6175]],
  NW11: [[-0.605,1.08,-2.6175],[0.715,1.08,-2.6175],[0.715,2.275,-2.6175],[-0.605,2.275,-2.6175]],
  NW12: [[0.715,1.08,-2.6175],[2.125,1.08,-2.6175],[2.125,2.275,-2.6175],[0.715,2.275,-2.6175]],
  Monolith: [[2.125,1.08,-2.6175],[5.235,1.08,-2.6175],[5.235,3.46,-2.6175],[2.125,3.46,-2.6175]],
  WW1: [[-5.235,0.0,2.6175],[-5.235,0.0,1.6975],[-5.235,1.08,1.6975],[-5.235,1.08,2.6175]],
  WW2: [[-5.235,0.0,1.6975],[-5.235,0.0,0.0975],[-5.235,1.08,0.0975],[-5.235,1.08,1.6975]],
  WW3: [[-5.235,0.0,0.0975],[-5.235,0.0,-0.9725],[-5.235,1.08,-0.9725],[-5.235,1.08,0.0975]],
  WW4: [[-5.235,0.0,-0.9725],[-5.235,0.0,-1.7925],[-5.235,1.08,-1.7925],[-5.235,1.08,-0.9725]],
  WW5: [[-5.235,0.0,-1.7925],[-5.235,0.0,-2.6175],[-5.235,1.08,-2.6175],[-5.235,1.08,-1.7925]],
  WW6: [[-5.235,1.08,2.6175],[-5.235,1.08,1.2825],[-5.235,2.275,1.2825],[-5.235,2.275,2.6175]],
  WW7: [[-5.235,1.08,1.2825],[-5.235,1.08,0.4075],[-5.235,2.275,0.4075],[-5.235,2.275,1.2825]],
  WW8: [[-5.235,1.08,0.4075],[-5.235,1.08,-1.3425],[-5.235,2.275,-1.3425],[-5.235,2.275,0.4075]],
  WW9: [[-5.235,1.08,-1.3425],[-5.235,1.08,-2.6175],[-5.235,2.275,-2.6175],[-5.235,2.275,-1.3425]],
  EW5: [[5.235,0.0,1.3625],[5.235,0.0,2.6175],[5.235,1.08,2.6175],[5.235,1.08,1.3625]],
  EW4: [[5.235,0.0,-0.2575],[5.235,0.0,1.3625],[5.235,1.08,1.3625],[5.235,1.08,-0.2575]],
  EW3: [[5.235,0.0,-1.3275],[5.235,0.0,-0.2575],[5.235,1.08,-0.2575],[5.235,1.08,-1.3275]],
  EW2: [[5.235,0.0,-2.1475],[5.235,0.0,-1.3275],[5.235,1.08,-1.3275],[5.235,1.08,-2.1475]],
  EW6: [[5.235,1.08,-2.6175],[5.235,1.08,-0.8425],[5.235,2.275,-0.8425],[5.235,2.275,-2.6175]],
  EW7: [[5.235,1.08,-0.8425],[5.235,1.08,0.5975],[5.235,2.275,0.5975],[5.235,2.275,-0.8425]],
  EW8: [[5.235,1.08,0.5975],[5.235,1.08,2.6175],[5.235,2.275,2.6175],[5.235,2.275,0.5975]],
  SW10: [[-4.75,0.0,2.6175],[-5.235,0.0,2.6175],[-5.235,1.08,2.6175],[-4.75,1.08,2.6175]],
  SW9: [[-3.665,0.0,2.6175],[-4.75,0.0,2.6175],[-4.75,1.08,2.6175],[-3.665,1.08,2.6175]],
  SW8: [[-2.645,0.0,2.6175],[-3.665,0.0,2.6175],[-3.665,1.08,2.6175],[-2.645,1.08,2.6175]],
  SW7: [[-1.625,0.0,2.6175],[-2.645,0.0,2.6175],[-2.645,1.08,2.6175],[-1.625,1.08,2.6175]],
  SW6: [[-0.63,0.0,2.6175],[-1.625,0.0,2.6175],[-1.625,1.08,2.6175],[-0.63,1.08,2.6175]],
  SW5: [[0.57,0.0,2.6175],[-0.63,0.0,2.6175],[-0.63,1.08,2.6175],[0.57,1.08,2.6175]],
  SW4: [[1.735,0.0,2.6175],[0.57,0.0,2.6175],[0.57,1.08,2.6175],[1.735,1.08,2.6175]],
  SW19: [[-4.315,1.08,2.6175],[-5.235,1.08,2.6175],[-5.235,2.275,2.6175],[-4.315,2.275,2.6175]],
  SW18: [[-3.34,1.08,2.6175],[-4.315,1.08,2.6175],[-4.315,2.275,2.6175],[-3.34,2.275,2.6175]],
  SW17: [[-2.3,1.08,2.6175],[-3.34,1.08,2.6175],[-3.34,2.275,2.6175],[-2.3,2.275,2.6175]],
  SW16: [[-1.1,1.08,2.6175],[-2.3,1.08,2.6175],[-2.3,2.275,2.6175],[-1.1,2.275,2.6175]],
  SW15: [[0.31,1.08,2.6175],[-1.1,1.08,2.6175],[-1.1,2.275,2.6175],[0.31,2.275,2.6175]],
  SW14: [[1.29,1.08,2.6175],[0.31,1.08,2.6175],[0.31,2.275,2.6175],[1.29,2.275,2.6175]]
}
// GIZA north.evaluate · alternative bounding boxes, approximate registration.
const corridor = {
  Nagoya: [[6.26,19.72,-90.16],[8.28,19.72,-90.16],[8.28,21.9,-90.16],[6.26,21.9,-90.16],[6.26,19.72,-81.1],[8.28,19.72,-81.1],[8.28,21.9,-81.1],[6.26,21.9,-81.1]],
  CEA: [[6.435,20.34,-90.55],[8.305,20.34,-90.55],[8.305,22.2,-90.55],[6.435,22.2,-90.55],[6.435,20.34,-81.32],[8.305,20.34,-81.32],[8.305,22.2,-81.32],[6.435,22.2,-81.32]]
}
// GIZA passage.evaluate · two floor series, one wall series, missing PF09 preserved.
const marks = {
  SW01: [6.76074,14.95188,-97.80076],
  SW02: [6.7603,14.408,-96.70959],
  SW03: [6.75976,13.74061,-95.37064],
  SW04: [6.75925,13.11288,-94.11126],
  SW05: [6.75865,12.36844,-92.61772],
  SW06: [6.75811,11.69766,-91.27195],
  SW07: [6.7575,10.94755,-89.76705],
  SW08: [6.75702,10.35382,-88.57586],
  SW09: [6.75645,9.64564,-87.15508],
  SW10: [6.75597,9.04397,-85.94797],
  SW11: [6.75564,8.63493,-85.12733],
  SW12: [6.75527,8.18736,-84.22939],
  SW13: [6.7548,7.60495,-83.06093],
  SW14: [6.75433,7.02028,-81.88793],
  SW15: [6.754,6.60671,-81.05819],
  SW16: [6.75355,6.05716,-79.95566],
  SW17: [6.75319,5.60393,-79.04635],
  SW18: [6.75296,5.32292,-78.48258],
  SW19: [6.75264,4.92408,-77.6824],
  SW20: [6.75206,4.20343,-76.2366],
  SW21: [6.75163,3.67542,-75.17726],
  SE01: [7.81559,14.94621,-97.78897],
  SE02: [7.81516,14.40686,-96.7069],
  SE03: [7.81463,13.74967,-95.3884],
  SE04: [7.81413,13.12648,-94.13811],
  SE05: [7.8135,12.35145,-92.5832],
  SE06: [7.81296,11.68406,-91.24425],
  SE07: [7.81235,10.93396,-89.73935],
  SE08: [7.81188,10.34702,-88.5618],
  SE09: [7.81134,9.67623,-87.21603],
  SE10: [7.81085,9.0757,-86.0112],
  SE11: [7.8105,8.63606,-85.12918],
  SE12: [7.81013,8.1783,-84.21078],
  SE13: [7.80966,7.60155,-83.05369],
  SE14: [7.80918,7.00329,-81.85341],
  SE15: [7.80885,6.59084,-81.02594],
  SE16: [7.8084,6.04016,-79.92113],
  SE17: [7.80804,5.58693,-79.01183],
  SE18: [7.80781,5.30819,-78.45261],
  SE19: [7.80749,4.90935,-77.65242],
  SE20: [7.80697,4.26349,-76.35666],
  SE21: [7.80664,3.85331,-75.53374],
  PF01: [6.76073,14.94689,-97.79076],
  PF02: [6.7603,14.4063,-96.70618],
  PF03: [6.75976,13.7397,-95.36882],
  PF04: [6.75925,13.11345,-94.11239],
  PF05: [6.75865,12.3715,-92.62386],
  PF06: [6.75811,11.69822,-91.27309],
  PF07: [6.7575,10.94801,-89.76796],
  PF08: [6.75702,10.35336,-88.57496],
  PF10: [6.75596,9.03751,-85.93502],
  PF11: [6.75563,8.6296,-85.11664],
  PF12: [6.75526,8.17512,-84.20484],
  PF13: [6.7548,7.59986,-83.0507],
  PF14: [6.75433,7.01722,-81.88179],
  PF15: [6.754,6.60353,-81.05182],
  PF16: [6.75355,6.05376,-79.94884],
  PF17: [6.75318,5.59962,-79.03771],
  PF18: [6.75296,5.31748,-78.47167],
  PF19: [6.75263,4.9183,-77.6708],
  PF20: [6.75205,4.19437,-76.21841],
  PF21: [6.75162,3.66737,-75.16112],
  PW01: [6.75984,13.83783,-95.56569],
  PW02: [6.75933,13.21282,-94.31176],
  PW03: [6.75858,12.27893,-92.43814],
  PW04: [6.75803,11.60123,-91.0785],
  PW05: [6.75764,11.12262,-90.11827],
  PW06: [6.75732,10.7215,-89.31354],
  PW07: [6.75682,10.09593,-88.05847],
  PW08: [6.7564,9.58559,-87.03459],
  PW09: [6.75608,9.18821,-86.23736],
  PW10: [6.75538,8.31891,-84.49331],
  PW11: [6.75499,7.83803,-83.52854],
  PW12: [6.75445,7.16747,-82.18323],
  PW13: [6.75421,6.86754,-81.58149],
  PW14: [6.75389,6.4721,-80.78813],
  PW15: [6.75352,6.01376,-79.86859],
  PW16: [6.75325,5.6837,-79.20639],
  PW17: [6.7527,4.99807,-77.83084],
  PW18: [6.75225,4.43889,-76.70898],
  PW19: [6.75197,4.09987,-76.02882],
  PW20: [6.7516,3.63428,-75.09474]
}
const junction39 = [7.27964, 4.39166, -76.61402]
const passageUp = {
  actual_floor: [7.28003,5.05909,-75.2496],
  plug_foot: [7.28013,5.21981,-74.92104],
  plug_upper_1883: [7.2813,7.21207,-70.84831]
}

export function cheops(THREE, en) {
  const group = new THREE.Group()
  group.name = 'Khufu · P25'
  const t = (de, english) => en ? english : de
  const gold = 0xffcf82, cream = 0xffedc3, aqua = 0x58ede1, red = 0xf98b65
  const inch = .0254, s = stations
  const add = (a,b) => a.map((v,i) => v + b[i])
  const local = a => add(centre,a)
  const half = (a,b) => a.map((v,i) => (v+b[i])/2)
  const vector = p => new THREE.Vector3(...p)

  // Batch transparent faces and strokes separately. All strokes have symbolic widths.
  const batches = new Map()
  function batch(kind, color, opacity, pts, size = 0) {
    const key = [kind,color,opacity,size].join('/')
    if (!batches.has(key)) batches.set(key,{kind,color,opacity,size,xyz:[]})
    const {xyz} = batches.get(key)
    for (const pt of pts) xyz.push(...pt)
  }
  function line(pts, color, opacity = 1, loop = false) {
    for (let i=1; i<pts.length; i++) batch('line',color,opacity,[pts[i-1],pts[i]])
    if (loop) batch('line',color,opacity,[pts.at(-1),pts[0]])
  }
  function face(p, color, opacity) {
    for (let i=2; i<p.length; i++) batch('face',color,opacity,[p[0],p[i-1],p[i]])
  }
  function dot(p,color,size=4) { batch('dot',color,1,[p],size) }
  function rectangle(x0,x1,y,z0,z1) { return [[x0,y,z0],[x1,y,z0],[x1,y,z1],[x0,y,z1]] }
  function box(a,b,color,alpha) {
    line(a,color,.95,true)
    line(b,color,.95,true)
    for (let i=0; i<4; i++) {
      const j = (i+1)%4
      line([a[i],b[i]],color,.84)
      face([a[i],a[j],b[j],b[i]],color,alpha)
    }
  }
  function axis(a,b,r,color) {
    const start = vector(a), end = vector(b)
    const bar = new THREE.Mesh(
      new THREE.CylinderGeometry(r,r,start.distanceTo(end),10),
      new THREE.MeshBasicMaterial({color,transparent:true,opacity:.77,depthWrite:false})
    )
    bar.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),end.sub(start).normalize())
    bar.position.set(...half(a,b))
    bar.renderOrder = 1
    group.add(bar)
    line([a,b],cream,.96)
  }

  // Ideal casing after Petrie §25. Ten-metre contours, twenty-metre pavement grid.
  const radius = 9068.8*inch/2, height = 5776*inch
  const apex = [0,height,0], base = rectangle(-radius,radius,0,-radius,radius)
  line(base,gold,.78,true)
  for (let i=0; i<4; i++) {
    const a=base[i], b=base[(i+1)%4]
    line([a,apex],cream,.79)
    face([a,b,apex],i%2 ? 0x57b8cc : gold,i%2 ? .058 : .045)
    for (let j=1; j<8; j++) line([a.map((v,k) => v+(b[k]-v)*j/8),apex],cream,.072)
  }
  for (let y=10; y<height; y+=10) {
    const r=radius*(1-y/height)
    line(rectangle(-r,r,y,-r,r),gold,y%50===0 ? .29 : .145,true)
  }
  for (let n=-100; n<=100; n+=20) {
    line([[n,0,-radius],[n,0,radius]],aqua,.12)
    line([[-radius,0,n],[radius,0,n]],aqua,.12)
  }
  dot(apex,cream,4)

  // The straight strokes through §64 stations show directions, not a tunnel envelope.
  axis(s.entrance,s.descending_end,.26,gold)
  axis(s.descending_end,s.lower_north_end,.22,gold)
  axis(s.lower_south_start,s.lower_south_end,.22,gold)
  axis(passageUp.actual_floor,s.ascending_end,.24,gold)
  axis(s.ascending_end,s.gallery_virtual_end,.36,aqua)
  line([junction39,passageUp.actual_floor],gold,.65)
  axis(passageUp.plug_foot,passageUp.plug_upper_1883,.32,red)
  Object.values(s).forEach(p => dot(p,aqua,5))
  dot(junction39,red,5)
  for (const [id,p] of Object.entries(marks)) {
    dot(p,id[0]==='S' ? cream : id[1]==='F' ? aqua : 0x84bdf4,3)
    if (id.startsWith('SW')) line([p,marks['SE'+id.slice(2)]],gold,id==='SW21' ? 1 : .68)
  }
  face([marks.SW20,marks.SW21,marks.SE21,marks.SE20],red,.56)
  for (const [key,pts] of Object.entries(corridor)) {
    box(pts.slice(0,4),pts.slice(4),key==='CEA' ? gold : aqua,.11)
  }

  // Antechamber. Mean dimensions with Smyth groove intervals on each wall.
  const ax=284.4*inch, ay=1692.6*inch, az=113.7*inch, top=ay+149.35*inch
  const ante = y => rectangle(ax-32.5*inch,ax+32.5*inch,y,az,az+116.30*inch)
  box(ante(ay),ante(top),gold,.09)
  for (const [side,drop,intervals] of [
    [1,46.2,[[19.5,36],[39.6,61.6],[66.4,88.2],[93.5,116]]],
    [-1,37.5,[[20.2,37.3],[41,62.7],[68,89.8],[95.2,116.5]]]
  ]) {
    for (const [start,end] of intervals) {
      const point = (z,y) => [ax+side*32.5*inch,y,az+z*inch]
      const a = top-drop*inch
      const strip = [point(start,ay),point(end,ay),point(end,a),point(start,a)]
      face(strip,red,.2)
      line(strip,gold,.55,true)
    }
  }

  // King's Chamber. Historical levels and modern wall faces keep distinct dimensions.
  const x = 206.4*inch, z = 103.2*inch, ceiling = 230.1*inch
  const frame = y => rectangle(-x,x,y,-z,z).map(local)
  box(frame(0),frame(ceiling),gold,.04)
  face(frame(0),0xc47e5d,.43)
  for (const [id,pts] of Object.entries(fronts)) {
    const row = pts.map(local)
    const shade = id==='Monolith' ? aqua : (Number.parseInt(id.slice(2))%2 ? 0xab5644 : 0xe7a177)
    face(row,shade,.36)
    line(row,cream,.42,true)
  }
  // Petrie §53, tenths of inches from the visible east end, centred as a set.
  const north = [0,224,679,1204,1695,2234,2682,3263,3890,4123]
  const south = [0,178,636,1166,1676,2230,2688,3281,3889,4123]
  const joint = (v,depth) => local([(2061.5-v)*inch/10,ceiling,depth])
  north.forEach((v,i) => {
    const a = joint(v,-z), b = joint(south[i],z)
    line([a,b],cream,.81)
    if (i===0) return
    const c = joint(north[i-1],-z), d = joint(south[i-1],z)
    face([a,b,d,c],i%2 ? red : gold,.23)
    line([a,c],i%2 ? gold : aqua)
    line([b,d],i%2 ? gold : aqua)
  })

  // Coffer on its historic footprint, simplified to its outside and inner recess.
  const rotation=Math.asin((56.54-53.32)/89.62)
  function rim(w,n,y,l,d) {
    return rectangle(w,w+d,y,n,n+l).map(([u,h,v]) => local([
      -x+(53.32+u*Math.cos(rotation)+v*Math.sin(rotation))*inch,
      h*inch,-z+(50.06+v*Math.cos(rotation)-u*Math.sin(rotation))*inch
    ]))
  }
  const outer=rim(0,0,41.31,89.62,38.50), inner=rim(5.82,5.67,41.31,78.06,26.81)
  box(rim(0,0,0,89.62,38.50),outer,red,.54)
  box(rim(5.82,5.67,6.89,78.06,26.81),inner,gold,.23)
  for(let i=0; i<4; i++) {
    const j=(i+1)%4
    face([outer[i],outer[j],inner[j],inner[i]],cream,.8)
  }

  // Independent end profiles. Only the two roof edges are carried across as guides.
  for (let i=1; i<=5; i++) {
    const [east,west]=['E','W'].map(side => {
      const [roof,floor]=profiles['C'+i+side].map(chain => chain.map(local))
      const contour = roof.concat([...floor].reverse())
      line(contour,gold,.99,true)
      line(roof,aqua)
      const polygon=contour.map(([,y,z]) => new THREE.Vector2(z,y))
      for (const tri of THREE.ShapeUtils.triangulateShape(polygon,[])) {
        face(tri.map(idx => contour[idx]),i===5 ? aqua : gold,.27)
      }
      return roof
    })
    line([east[0],west.at(-1)],aqua,.53)
    line([east.at(-1),west[0]],aqua,.53)
  }
  for (const {kind,color,opacity,size,xyz} of batches.values()) {
    const g = new THREE.BufferGeometry()
    g.setAttribute('position',new THREE.Float32BufferAttribute(xyz,3))
    const opts = {color,opacity,transparent:true,depthWrite:false}
    const obj = kind==='face'
      ? new THREE.Mesh(g,new THREE.MeshBasicMaterial({...opts,side:THREE.DoubleSide,forceSinglePass:true}))
      : kind==='line'
        ? new THREE.LineSegments(g,new THREE.LineBasicMaterial(opts))
        : new THREE.Points(g,new THREE.PointsMaterial({...opts,size,sizeAttenuation:false}))
    obj.renderOrder=kind==='face' ? 0 : kind==='line' ? 2 : 3
    group.add(obj)
  }

  const study = 'https://github.com/AlexanderR1991/VENUS/blob/main/research/plateau/cheops.md'
  const sourceLabel = t('Messbuch und Quellen','Measurements and sources')
  const pins = [
    {
      id:'north', at:half(corridor.Nagoya[0],corridor.Nagoya[6]),
      label:t('Nordkorridor','North corridor'), title:t('Zwei Schätzungen für einen Raum','Two estimates of one space'),
      text:t('Myonenmessungen ergeben 9,06 m (türkis) und 9,23 m (gold). Die Rahmen zeigen denselben Korridor. Seine Lage im Modell ist angenähert.',
        'Muon data give lengths of 9.06 m (teal) and 9.23 m (gold). Both frames show the same corridor. Their placement is approximate.'),
      source:'https://doi.org/10.1038/s41467-023-36351-0',sourceLabel:t('Procureur et al. · Tab. 1','Procureur et al. · Table 1')
    },
    {
      id:'descent', at:marks.SE21,
      label:t('Abstieg','Descent'), title:t('Eine schräge Bodenfuge','A slanting floor joint'),
      text:t('An Fuge 21 liegt das Ostende 39,88 cm näher am Eingang. Smyth maß beide Seiten. Petrie liefert eine Gegenprobe für die Westseite.',
        'At joint 21 the east end lies 39.88 cm closer to the entrance. Smyth measured both sides. Petrie provides a cross-check on the west.'),
      source:study+'#abstieg',sourceLabel
    },
    {
      id:'gallery', at:half(s.ascending_end,s.gallery_virtual_end),
      label:t('Galerie','Gallery'), title:t('Der Weg zur Vorkammer','Towards the antechamber'),
      text:t('Die türkise Linie steigt über 42,89 m horizontalen Weg um 21,24 m. Petries oberer Punkt liegt auf der verlängerten Sohle. Hinter der Stufe folgt die Vorkammer.',
        'The teal line rises 21.24 m over a horizontal run of 42.89 m. Petrie’s upper point lies on the extended floor line. The antechamber follows the step.'),
      source:study+'#galerie',sourceLabel
    },
    {
      id:'king', at:local([0,ceiling/2,0]),
      label:t('Königskammer','King’s Chamber'), title:t('Fünf Räume über der Decke','Five spaces above the ceiling'),
      text:t('Der Kammerboden liegt rund 43 m über dem Pflaster. Von hier bis zum inneren First sind es etwa 21 m. Die unebenen Stirnprofile stammen aus Zeichnungen.',
        'The floor is about 43 m above the pavement. The inner roof ridge rises another 21 m. The irregular end profiles come from drawings.'),
      source:study+'#kammer',sourceLabel
    },
    {
      id:'lower', at:s.subterranean_roof,
      label:t('Felskammer','Rock chamber'), title:t('Unter dem Pflaster','Below the pavement'),
      text:t('Petries Messpunkt an der Felsdecke liegt 26,82 m tief. Die Gangstücke enden an ihren Messpunkten. Die Form der Kammer bleibt offen.',
        'Petrie’s roof station lies 26.82 m below pavement level. Each passage segment stops at its survey point. The chamber outline remains open.'),
      source:study+'#felskammer',sourceLabel
    }
  ]
  const views = {
    north:{target:[7.3,20,-86],distance:19,yaw:-1.12,pitch:.35},
    descent:{target:half(marks.SW20,marks.SE21),distance:5.7,yaw:-.61,pitch:1.04},
    gallery:{target:[7,32,-18],distance:74,yaw:-1.36,pitch:.19},
    king:{target:local([0,10,0]),distance:38,yaw:-.85,pitch:.17},
    lower:{target:[5,-29,7],distance:53,yaw:-1.14,pitch:.34}
  }
  return {group,target:[0,51,-6],distance:304,yaw:-1.33,pitch:.17,pins,views}
}
