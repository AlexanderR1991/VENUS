// Zawyet el-Aryan. Local metres, y = 0 on the paving, north = -z.
// The south face is cut away. Dimensions and assumptions in research/plateau/wanne.md.
export function zawyet(THREE, en) {
  const group = new THREE.Group(), lid = new THREE.Group()
  group.add(lid)
  const t = (de, english) => en ? english : de
  const x = -6.14, z = 0.27, rim = 0.12
  const explorer = 'https://pyramidexplorer.org/explorer/'
  let seed = 1905
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647

  // Neutral, repeatable grain. World-space planar UVs avoid stretching on the cut faces.
  const pixels = new Uint8Array(128 * 128 * 4)
  for (let i = 0; i < pixels.length; i += 4) {
    const sx = (i / 4) % 128, sy = Math.floor(i / 512)
    const streak = Math.sin(.295 * sx + 2 * Math.cos(.098 * sy)) * Math.cos(.246 * sy)
    const n = Math.floor((rand() < 0.09 ? 60 : 161) + rand() * 79 + 14 * streak)
    pixels.set([n, n, n, 255], i)
  }
  const grain = new THREE.DataTexture(pixels, 128, 128)
  grain.wrapS = grain.wrapT = THREE.RepeatWrapping
  grain.generateMipmaps = true
  grain.minFilter = THREE.LinearMipmapLinearFilter
  grain.magFilter = THREE.LinearFilter
  grain.needsUpdate = true
  const stone = new THREE.MeshStandardMaterial({
    vertexColors: true, map: grain, roughness: 0.84, side: THREE.DoubleSide
  })
  let vertices = [], colors = [], uv = []
  function triangle(a, b, c, color) {
    const u = new THREE.Vector3(...b).sub(new THREE.Vector3(...a))
    const v = new THREE.Vector3(...c).sub(new THREE.Vector3(...a))
    const normal = u.cross(v)
    const flat = Math.abs(normal.y) > Math.max(Math.abs(normal.z), Math.abs(normal.x))
    for (const p of [a, b, c]) {
      vertices.push(...p)
      colors.push(color.r, color.g, color.b)
      uv.push((flat || Math.abs(normal.z) > Math.abs(normal.x) ? p[0] : p[2]) * 1.8,
              (flat ? p[2] : p[1]) * 1.8)
    }
  }
  function finish(parent) {
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
    geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3))
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
    geo.computeVertexNormals()
    parent.add(new THREE.Mesh(geo, stone))
    vertices = []; colors = []; uv = []
  }
  function join(a, b, color) {
    for (let i = 0; i < a.length; i++) {
      const j = (i + 1) % a.length
      triangle(a[i], b[i], b[j], color)
      triangle(a[i], b[j], a[j], color)
    }
  }
  function cap(r, color) {
    for (let i = 2; i < r.length; i++) triangle(r[0], r[i-1], r[i], color)
  }
  function rectangle(w, e, n, s, h) {
    return [[w,h,n], [e,h,n], [e,h,s], [w,h,s]]
  }
  function tint(hex, factor = 1) { return new THREE.Color(hex).multiplyScalar(factor) }
  const rose = 0xc07e64, sand = 0xe2c699
  function block(w, e, n, s, bottom, top, hex) {
    const bevel = Math.min(0.026, (top - bottom) / 10)
    const face = tint(hex, 0.78 + rand() * 0.32)
    const a = rectangle(w, e, n, s, bottom)
    const b = rectangle(w, e, n, s, top - bevel)
    const c = rectangle(w+bevel, e-bevel, n+bevel, s-bevel, top)
    cap(a, face)
    join(a, b, face)
    join(b, c, face.clone().multiplyScalar(.69))
    cap(c, face)
  }

  // A 4.50 m platform. Only the paving block around the vat has exact plan dimensions.
  for (let layer = 0; layer < 4; layer++) {
    const rows = layer ? [-5.85,-3.6,-1.2,1.2,3.6,5.85] : [-5.85,-3.65,z-1.575,z+1.575,3.9,5.85]
    const top = layer ? -1.2 - (layer - 1) * 1.1 : 0
    for (let i = 1; i < rows.length; i++) {
      const middle = !layer && i === 3
      const bays = middle ? [[-12.5,x-1.11], [x+1.11,12.5]] : [[-12.5,12.5]]
      for (const [left, right] of bays) {
        const count = Math.round((right-left) / (2.1 + rand() * 0.7))
        let w = left
        for (let j = 1; j <= count; j++) {
          const e = j === count ? right : left + (right-left)*j/count + (rand()-.5)*.49
          const granite = (i === 3 || layer && (i === 2 || i === 4)) && Math.abs(w+e) < 16
          block(w, e, rows[i-1], rows[i], top - (layer ? 1.1 : 1.2), top, granite ? rose : sand)
          w = e
        }
      }
    }
  }
  // Inclined northern rock faces. Lower landing and a shortened section of the access cut.
  for (const sign of [-1, 1]) {
    const contour = (h, noise) => {
      const f = Math.max(0, h / 21)
      const edge = sign * (12.5 + 1.5*f)
      const gate = 3.4 + sign * (2.8 + 1.45*f)
      const north = -5.85 - 1.4*f
      const faces = [[gate,h,-10], [gate,h,north]]
      for (let i=1; i<=12; i++) {
        const px = gate + (edge-gate)*i/12
        faces.push([px,h,north + (rand()-.5)*noise])
      }
      faces.push([edge,h,5.85+1.4*f], [edge+sign*1.6,h,5.85+1.4*f], [edge+sign*1.6,h,-10])
      return faces
    }
    let h = -4.5, a = contour(h, 0)
    cap([a[0],a[1],a[13],a[16]], tint(0x88664a))
    cap([a[13],a[14],a[15],a[16]], tint(0x88664a))
    while (h < 21) {
      h = Math.min(21, h + 0.4 + rand()*1.7)
      const b = contour(h, h === 21 ? 0 : .28)
      join(a, b, tint(0xc9a980, .74 + rand()*.31))
      a = b
    }
    // Top of the L-shaped section, split at the inside corner.
    cap([a[0],a[1],a[13],a[16]], tint(sand))
    cap([a[13],a[14],a[15],a[16]], tint(sand))
  }
  // Small limestone courses lining the foot of the rock face.
  for (const [left,right] of [[-12.5,.6],[6.2,12.5]]) {
    for (let tier=0; tier<5; tier++) {
      let w=left
      const north=-6.08-tier*.037
      while (w < right) {
        const e = right-w < 2.2 ? right : w + 1 + .68*rand()
        block(w,e,north,north+.29,tier*.48,(tier+1)*.48,sand)
        w=e
      }
    }
  }
  for (let j=0; j<8; j++) {
    const n = -22.15 + j * 16.3 / 8
    block(.6, 6.2, n, n+16.3/8, -3.2, 0, sand)
  }
  // The upper stair and the start of the ramp are outside this section.
  const run = .41
  for (const sign of [-1,1]) {
    const mid = 3.4 + sign * 1.375
    for (let i=0; i<24; i++) {
      block(mid-.775, mid+.775, -22.15-(i+1)*run, -22.15-i*run, -3.2,
            (i+1)*run*Math.tan(25*Math.PI/180), sand)
    }
  }
  for (const [w,e] of [[.6,1.25],[2.8,4],[5.55,6.2]]) {
    const h = 24 * run * Math.tan(25*Math.PI/180)
    const a = rectangle(w,e,-22.15-24*run,-22.15,-3.2)
    const b = rectangle(w,e,-22.15-24*run,-22.15,0)
    b[0][1] = b[1][1] = h
    join(a,b,tint(0xb19471)); cap(b,tint(sand)); cap(a,tint(0x88664a))
  }

  // Ellipse sampled in quadrants. Rectangle corners coincide with ring vertices.
  const ring = (rx, rz, h, rect = false) => Array.from({length:96}, (_,i) => {
    const angle = i * Math.PI / 48, u = Math.cos(angle), v = Math.sin(angle)
    const div = rect ? Math.max(Math.abs(u), Math.abs(v)) : 1
    return [x+rx*u/div, h, z+rz*v/div]
  })
  const foot = ring(1.11,1.575,-1.2,true), slab = ring(1.11,1.575,0,true)
  cap(foot,tint(rose)); join(foot,slab,tint(rose))
  let last = slab
  for (const [rx, rz, h, hex] of [
    [.78,1.30,0,rose], [.75,1.27,.022,0xd39879], [.75,1.27,.1,rose],
    [.73,1.25,rim,0xe2a684], [.545,1.065,rim,0xd69375], [.53,1.05,.105,rose],
    [.53,1.05,-.65,0xa76550], [.53,1.05,-.75,0x704438],
    [.53,1.05,-.88,0x88503f], [.48,1,rim-1.05,0x794435]
  ]) {
    const next = ring(rx,rz,h)
    join(last,next,tint(hex))
    last = next
  }
  cap(last,tint(0x6e4038))
  finish(group)

  last = ring(.925,1.45,rim)
  cap(last,tint(0x854d40))
  for (const [rx,rz,h] of [[.95,1.475,.025],[.95,1.475,.40],[.92,1.445,.43]]) {
    const next = ring(rx,rz,rim+h)
    join(last,next,tint(0xc68166))
    last = next
  }
  cap(last,tint(0xd38f73))
  for (const s of [-1,1]) for (const d of [-1,1]) {
    const a = x + s*.77, b = z + d*.76
    block(a-.125,a+.125,b-.12,b+.12,rim+.04,rim+.21,rose)
  }
  finish(lid)

  const lines = []
  function ruler(a,b,tick) {
    lines.push(...a,...b)
    for (const p of [a,b]) lines.push(...p.map((v,i)=>v-tick[i]),...p.map((v,i)=>v+tick[i]))
  }
  ruler([-12.5,.04,6.5],[12.5,.04,6.5],[0,0,.26])
  ruler([14.5,0,7.8],[14.5,21,7.8],[.35,0,0])
  ruler([x+1.04,.05,z-1.05],[x+1.04,.05,z+1.05],[.06,0,0])
  ruler([x-.53,.05,z+1.47],[x+.53,.05,z+1.47],[0,0,.06])
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(lines,3))
  group.add(new THREE.LineSegments(geo, new THREE.LineBasicMaterial({color:0xffde9d,transparent:true,opacity:.85})))

  return {
    group, lid, lift: 1.8, target: [0,7,-5], distance: 55, yaw:.105, pitch:.67,
    views: {
      vessel:{target:[x,.88,z],distance:6.4,yaw:1.04,pitch:.55},
      ramp:{target:[3.4,1.9,-26.75],distance:18,yaw:-.58,pitch:.59},
      pit:{target:[0,7,-4],distance:56,yaw:-.41,pitch:.43}
    },
    pins: [
      {id:'vessel', at:[x,.61,z], label:t('Granitwanne','Granite vat'),
       title:t('Die verschlossene Wanne','The sealed vat'),
       text:t('Innen 2,10 × 1,06 m, also fast 2 zu 1. Die Wanne ist 1,05 m tief. Als Barsanti 1905 den Deckel abhob, fand er nur einen dunklen Streifen an der Innenwand.',
              'At 2.10 × 1.06 m inside, the vat is nearly twice as long as it is wide. It is 1.05 m deep. When Barsanti lifted the lid in 1905, he found only a dark band on the inner wall.'),
       source:'https://github.com/AlexanderR1991/VENUS/blob/main/research/plateau/wanne.md',sourceLabel:t('Fundbericht, Foto und Maße','Report, photograph and dimensions')},
      {id:'pit',at:[11,16,-6.5],label:t('Grube','Pit'),
       title:t('21 Meter bis zum Pflaster','21 metres down to the paving'),
       text:t('Die Grube misst am Boden 25 × 11,70 m. Im Schnitt sieht man unter dem Pflaster weitere 4,50 m Fundament. Die Südwand ist ausgeblendet.',
              'The pit measures 25 × 11.70 m at floor level. Beneath the paving lies another 4.50 m of masonry. The south wall is cut away.'),
       source:'https://alexanderr1991.github.io/Vera/research/zawyet/viewer.html'+(en?'?lang=en':''),sourceLabel:t('Vera · Grube vermessen','Vera · Measure the pit')},
      {id:'ramp',at:[3.4,3.4,-28],label:t('Nordrampe','North ramp'),
       title:t('Zwei Treppen, eine Bahn','Two stairways, one slide'),
       text:t('Die Rampe mündet 3,40 m östlich der Grubenmitte. Der Ausschnitt zeigt den unteren Abschnitt. Über die glatte Bahn könnten Arbeiter Steine abgesenkt haben.',
              'The ramp enters 3.40 m east of the centre of the pit. This section shows just the lower end. Workers may have lowered stones along the smooth strip.'),
       source:explorer,sourceLabel:'Pyramid Explorer · Zawyet II–V'}
    ]
  }
}
