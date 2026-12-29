import {forms, elevations} from './plateau-data.js'

const radii = [6371,6051.8,2439.7]
export const volume = p => p.side**2*p.height/3
export const difference = i => 100*(volume(forms[0])/volume(forms[i])/(radii[0]/radii[i])**3-1)
const east = i => (i/3600+31.1-31.134204)*96506.43
const south = j => (29.979180-30+j/3600)*110852.09
const level = i => elevations[i]-2-59
const gold = 0xffdc98

// Anti-aliased metre grid and topographic lines on the surface itself.
function surveying(material, terrain) {
  material.customProgramCacheKey = () => 'survey-' + terrain
  material.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 here;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nhere=position;')
    shader.fragmentShader = 'varying vec3 here;\nfloat iso(float v){float d=max(fwidth(v),.0001);return (1.-smoothstep(.0,d,abs(fract(v+.5)-.5)))*(1.-smoothstep(.2,.8,d));}\n'+
      shader.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n'+(terrain ?
        'float net=max(iso(here.x*.01),iso(here.z*.01));diffuseColor.rgb+=vec3(.064,.102,.127)*(.34*net+.48*iso(here.y*.2));':
        'diffuseColor.rgb*=1.-.20*iso(here.y*.10);'))
  }
  return material
}

function relief(T, raw) {
  const geo = new T.PlaneGeometry(1,1,179,179)
  const pos = geo.attributes.position, colors = []
  for (let k=0;k<pos.count;k++) {
    const x=east(k%180), z=south(Math.floor(k/180))
    let y=level(k), shade=1
    if (!raw) for (const p of forms) {
      const r=Math.max(Math.abs(x-p.x),Math.abs(z-p.z))-p.side/2
      y=T.MathUtils.lerp(p.y-.38,y,T.MathUtils.smoothstep(r,23,105))
      shade*=.39+.61*T.MathUtils.smoothstep(r,-7,68)
    }
    const color=new T.Color(0x102734).lerp(new T.Color(raw?0xe1b26a:0x436575), T.MathUtils.smoothstep(y,-56,raw?55:80))
    colors.push(...color.multiplyScalar(shade).toArray())
    pos.setXYZ(k,x,y,z)
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  geo.computeVertexNormals()
  const mesh=new T.Mesh(geo,surveying(new T.MeshStandardMaterial({vertexColors:true,roughness:1}),true))
  mesh.name='terrain'
  mesh.receiveShadow=true
  return mesh
}

function trace(T, points, color=gold, dashed=false) {
  const g=new T.BufferGeometry().setFromPoints(points.map(p=>new T.Vector3(...p)))
  const m=dashed ? new T.LineDashedMaterial({color,dashSize:7,gapSize:5}) : new T.LineBasicMaterial({color})
  return new T.Line(g,m).computeLineDistances()
}

function pyramid(T,p,cut=0) {
  const group=new T.Group(), a=p.side/2, h=p.height
  const base=[[-a,0,a],[a,0,a],[a,0,-a],[-a,0,-a]]
  const cap=base.map(([x,,z])=>[x*cut,(1-cut)*h,z*cut])
  const coords=[]
  for(let i=0;i<4;i++) {
    const j=(i+1)%4
    coords.push(base[i],base[j],cap[i])
    if(cut) coords.push(cap[i],base[j],cap[j])
    group.add(trace(T,[base[i],cap[i]],0xffe6b5))
    if(cut) group.add(trace(T,[cap[i],[0,h,0]],gold,true))
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(coords.flat(),3))
  geo.computeVertexNormals()
  const face=new T.Mesh(geo,surveying(new T.MeshStandardMaterial({color:0xe9c389,roughness:1}),false))
  face.castShadow=true
  group.add(face,trace(T,[...base,base[0]]))
  if(cut) {
    const top=new T.Mesh(new T.PlaneGeometry(2*a*cut,2*a*cut),new T.MeshStandardMaterial({color:0xc78750}))
    top.rotation.x=-Math.PI/2
    top.position.y=(1-cut)*h
    top.castShadow=true
    group.add(top,trace(T,[...cap,cap[0]]))
  }
  group.position.set(p.x,p.y,p.z)
  group.rotation.y=p.rotation
  return group
}

function planet(T,group,p,i) {
  // Common radius scale, symbolic placement.
  const R=radii[i]*.0105, H=295
  const globe=new T.Mesh(new T.SphereGeometry(R,48,28),new T.MeshStandardMaterial({color:[0x58a4d5,0xeab773,0xbeb9b0][i],roughness:.7}))
  globe.position.set(p.x,H,p.z)
  group.add(globe,trace(T,[[p.x,p.height+p.y,p.z],[p.x,H-R,p.z]],gold,true))
  const grid=new T.LineBasicMaterial({color:0xfff4da,transparent:true,opacity:.35})
  for (let j=-3;j<=11;j++) {
    const ring=[]
    for(let n=0;n<=96;n++) ring.push(new T.Vector3().setFromSphericalCoords(R*1.004,
      j<=3 ? j*Math.PI/8+Math.PI/2 : n*Math.PI/48, j<=3 ? n*Math.PI/48 : j*Math.PI/8))
    globe.add(new T.Line(new T.BufferGeometry().setFromPoints(ring),grid))
  }
  return [p.x,H+R,p.z]
}

export function plateau(T,en,mode,fraction) {
  const group=new T.Group(),pins=[],views={}
  const t=(de,english)=>en?english:de
  const raw=mode==='terra', planets=mode==='planeten', erosion=mode==='form'
  group.add(relief(T,raw))
  if (raw) {
    const spots=[[123,76,42,t('Cheops','Khufu')],[101,164,5,t('Süden','South')],[74,29,6,t('Nordwest','Northwest')]]
    for (const [i,j,drop,name] of spots) {
      const at=[east(i),level(i+180*j)+1,south(j)]
      const id='r'+drop
      pins.push({id,at,label:name+' · '+drop+' m',drop})
      views[id]={target:at,distance:960,pitch:.62,yaw:.55}
    }
    return {group,pins,views,target:[-510,0,600],distance:5500,yaw:.83,pitch:1.04}
  }

  const names=en?['Khufu','Khafre','Menkaure']:['Cheops','Chephren','Mykerinos']
  const worlds=en?['Earth','Venus','Mercury']:['Erde','Venus','Merkur']
  let form,mirror
  for(const [i,p] of forms.entries()) {
    if(erosion && i) continue
    const id='p'+i,tip=[p.x,p.y+p.height,p.z]
    form=pyramid(T,p,erosion?fraction:0)
    group.add(form)
    if (erosion) continue
    const at=planets?planet(T,group,p,i):tip
    pins.push({id,at,index:i,label:planets?worlds[i]:names[i]})
    views[id]={target:[p.x,p.y+p.height*.48,p.z],distance:p.side*2.35,yaw:.63,pitch:.43}
    if(!planets) group.add(trace(T,[tip,[p.x,166,p.z]],gold,true))
  }
  if(mode==='gizeh') {
    group.add(trace(T,forms.map(p=>[p.x,166,p.z])))
    // Reflect only the third centre across the line G1–G2, as in the radar control.
    const [,b,c]=forms, dx=c.x-b.x, dz=c.z-b.z
    const dot=(b.x*dx+b.z*dz)/(b.x**2+b.z**2)
    const mx=b.x+2*dot*b.x-dx, mz=b.z+2*dot*b.z-dz, edge=c.side/2
    mirror=new T.Group()
    mirror.visible=false
    const cyan=0x70edff
    mirror.add(trace(T,[[b.x,166,b.z],[mx,166,mz]],cyan,true))
    mirror.add(trace(T,[[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]].map(([u,v])=>[mx+u*edge,166,mz+v*edge]),cyan))
    const turn=Math.acos((b.x*dx+b.z*dz)/(Math.hypot(b.x,b.z)*Math.hypot(dx,dz)))
    const arc=[]
    for(let i=-16;i<=16;i++) {
      const alpha=Math.atan2(b.z,b.x)+i*turn/16
      arc.push([b.x+170*Math.cos(alpha),166,b.z+170*Math.sin(alpha)])
    }
    mirror.add(trace(T,arc,cyan))
    group.add(mirror)
    for (let i=0;i<2;i++) {
      const a=forms[i], b=forms[i+1], length=Math.hypot(a.x-b.x,a.z-b.z)
      const label=length.toLocaleString(en?'en':'de',{minimumFractionDigits:2,maximumFractionDigits:2})+' m'
      pins.push({id:'m'+i,at:[(a.x+b.x)/2,166,(a.z+b.z)/2],label,length,measure:true})
    }
  }
  if(erosion) {
    const p=forms[0]
    group.add(trace(T,[[0,p.height,0],[0,0,0],[0,0,p.side/2],[0,p.height,0]],0xa0e8ff))
    const cut=f=>{
      group.remove(form)
      form.traverse(o=>{o.geometry?.dispose();o.material?.dispose()})
      form=pyramid(T,p,f)
      group.add(form)
    }
    return {group,pins,views,cut,target:[0,46,0],distance:536,yaw:.57,pitch:.45}
  }
  return {group,pins,views,mirror,target:[-264,planets?155:67,327],distance:planets?1220:1080,yaw:.76,pitch:planets?.32:.46}
}
