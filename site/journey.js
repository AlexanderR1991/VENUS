import * as T from './vendor/three.module.min.js'
import {software} from './software.js'
import {cheops} from './cheops.js'
import {zawyet} from './zawyet.js'
import {nile} from './nile.js'
import {plateau} from './plateau.js'
import {chapters,detail} from './stations.js'

const $=id=>document.getElementById(id)
const en=document.documentElement.lang==='en', t=(de,english)=>en?english:de
const canvas=$('model'), stage=$('viewport'), scene=new T.Scene()
const camera=new T.PerspectiveCamera(40,1,.1,10000)
const context=canvas.getContext('webgl2',{alpha:true,antialias:true})
const renderer=context?new T.WebGLRenderer({canvas,context,alpha:true,antialias:true}):software(T,canvas)
canvas.dataset.renderer=context?'webgl':'software'
renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.9))
const sun=new T.DirectionalLight(0xffe6be,2.4)
sun.position.set(-1100,1100,1130)
sun.target.position.set(-290,0,350)
scene.add(new T.HemisphereLight(0xdbeeff,0x806454,1.35),sun,sun.target)
if(context) {
  sun.castShadow=true
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFSoftShadowMap
  Object.assign(sun.shadow.camera,{left:-780,right:780,top:780,bottom:-780,near:100,far:3000})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias=.65
  sun.shadow.mapSize.set(1536,1536)
}
const cache=new Map(), target=new T.Vector3(), tan=Math.tan(Math.PI/9)
let mode='',entry,data,yaw,pitch,distance,W,H,waiting=false,fraction=.5
const clamp=T.MathUtils.clamp
function update() {
  if(!waiting) requestAnimationFrame(draw)
  waiting=true
}
function draw() {
  waiting=false
  const d=distance*Math.cos(pitch)
  camera.position.set(d*Math.sin(yaw),distance*Math.sin(pitch),d*Math.cos(yaw)).add(target)
  camera.near=distance/1700
  camera.far=Math.max(distance*9,mode==='cheops'?600:mode==='zawyet'?150:8500)
  camera.aspect=W/H
  camera.updateProjectionMatrix()
  camera.lookAt(target)
  if(['gizeh','planeten','form','terra'].includes(mode)) scene.fog=new T.Fog(0x10232e,distance*1.04,distance*(mode==='terra'?1.84:2.16))
  else scene.fog=null
  sun.castShadow=!!context && ['gizeh','form','planeten'].includes(mode)
  renderer.render(scene,camera)
  const unit=distance*2*tan/H
  const factor=mode==='nil'?1000:1, span=unit*factor*(W<420?45:85)
  const power=10**Math.floor(Math.log10(span))
  const value=[1,2,5,10].map(v=>v*power).reduce((a,b)=>Math.abs(a-span)<Math.abs(b-span)?a:b)
  $('scale').style.width=(value/(unit*factor))+'px'
  $('scale').firstElementChild.textContent='≈ '+(value>=1000?value/1000+' km':value<1?Math.round(value*100)+' cm':value+' m')
  $('azimuth').style.transform='rotate('+yaw+'rad)'
  positionPins()
  canvas.dataset.scene=mode
}
function home(top=false) {
  if(data.mirror?.visible) top=true
  const view=(!top && entry && mode!=='planeten' && data.views?.[entry.id]) || data
  const aspect=W/H
  yaw=top?0:(view.yaw??0)
  pitch=top?1.5707:(view.pitch??1.32)
  target.fromArray(view.target)
  let minWidth=view.distance*.98
  if(view===data){
    minWidth=({gizeh:1730,planeten:1760,cheops:475,form:530,nil:520,zawyet:64,terra:5100})[mode]
    if(['gizeh','planeten'].includes(mode) && aspect<1.38 && !top) {
      yaw=.05
      pitch=mode==='planeten'?.55:.74
      minWidth=1570
      target.set(-285,mode==="planeten"?130:30,409)
    }
    if(top && ['gizeh','planeten'].includes(mode)) minWidth=1300
  }
  distance=Math.max(view.distance,minWidth/aspect)
  if(data.mirror?.visible){target.set(-320,85,352);distance=Math.max(2010,1660/aspect)}
  if(view===data && !top) {
    if(aspect<1.38 && (mode==="gizeh"||mode==="planeten")) distance=Math.max(distance,mode==="gizeh"?1540:1760)
    if(mode==="cheops") distance=Math.max(distance,389)
    if(mode==="terra") distance=Math.max(distance,6550)
  }
  if(top) distance=Math.max(distance,({gizeh:1650,planeten:1650,terra:7000,cheops:416,zawyet:112})[mode]||view.distance)
  update()
}
function resize() {
  const w=stage.clientWidth,h=stage.clientHeight
  if(!w||!h||W===w&&H===h) return
  const fit=!W || W!==w || Math.abs(H-h)>90
  W=w; H=h
  renderer.setSize(W,H,false)
  if(fit) home()
  else update()
}
function go(path) {
  if(location.hash==='#'+path) route()
  else location.hash=path
}
function pinPath(p) {
  if(mode==='nil' && (p.id==='giza'||p.id==='zawyet')) return p.id==='giza'?'gizeh':'zawyet'
  return mode+'/'+p.id
}
function buildPins() {
  const layer=$('pins'),list=$('station')
  list.replaceChildren(new Option(t('Alle anzeigen','Show all'),mode))
  layer.innerHTML='<svg aria-hidden="true"></svg>'
  for(const p of data.pins){
    const button=document.createElement('button')
    button.textContent=p.label
    button.dataset.pin=p.id
    if(p.measure) {button.className='measure'; button.disabled=true}
    else list.add(new Option(p.label,pinPath(p)))
    button.onclick=()=>go(pinPath(p))
    const path=document.createElementNS('http://www.w3.org/2000/svg','path')
    path.setAttribute('stroke','#ffdeaa')
    path.setAttribute('fill','none')
    layer.firstChild.append(path)
    layer.append(button)
    p.el=button
    p.path=path
  }
  if(mode==='gizeh') list.add(new Option(t('Spiegelprobe','Mirror test'),'gizeh/spiegel'))
  $('selectWrap').hidden=!data.pins.some(p=>!p.measure)
  list.options[0].textContent=entry?t('Zurück zur Übersicht','Back to overview'):t('Detail wählen …','Choose a detail …')
  list.value=entry?pinPath(entry):mode
}
function positionPins(){
  const used=[]
  for(const p of data.pins) {
    const v=new T.Vector3(...p.at).project(camera)
    const x=(v.x+1)*W/2,y=(1-v.y)*H/2
    const hide=v.z<0||v.z>1||x<2||x>W-2||y<7||y>H-5||
      (entry && data.views?.[entry.id] && mode!=='planeten') ||
      (p.measure && (W<550||entry||W/H<1.38))
    p.el.hidden=!!hide
    p.path.setAttribute('visibility',hide?'hidden':'visible')
    if(hide) continue
    const w=p.el.offsetWidth,h=p.el.offsetHeight
    const offset=data.mirror?.visible && p.id!=='p0'?w/2+12:mode==='nil'?({giza:-w/2-9,zawyet:w/2+9})[p.id]||0:0
    const left=clamp(x-w/2+offset,5,W-w-5)
    const pref=p.measure?0:p.id==='zawyet'?26:-h/2-(W<550?15:24)
    let top
    for(const dy of [pref,-pref,-70,66,-105,100]){
      top=clamp(y+dy-h/2,36,H-h-56)
      if(!used.some(([l,r,t,b])=>left<r+4&&left+w>l-4&&top<b+4&&top+h>t-4)) break
      top=null
    }
    if(top===null){p.el.hidden=true;p.path.setAttribute('visibility','hidden');continue}
    used.push([left,left+w,top,top+h])
    Object.assign(p.el.style,{left:left+'px',top:top+'px'})
    p.path.setAttribute('d','M'+x+' '+y+' L'+(left+w/2)+' '+(top+h/2)+' M'+(x-2)+' '+y+'a2,2 0 1,0 4,0a2,2 0 1,0 -4,0')
    p.el.setAttribute('aria-pressed',String(p===entry))
  }
}
function copy() {
  const card=detail(mode,entry), base=chapters[mode]
  $('legend').textContent=base.label
  $('kind').textContent=base.kind
  $('heading').textContent=card.title
  $('copy').textContent=card.text
  const extra=$('extras')
  extra.replaceChildren()
  if(card.note) {
    const n=document.createElement('div')
    n.style.whiteSpace='pre-line'
    n.textContent=card.note
    extra.append(n)
  }
  if(card.action) {
    const a=document.createElement('a')
    a.href=card.action[0]
    a.textContent=card.action[1]
    extra.append(a)
  }
  if(mode==='form') {
    extra.innerHTML='<label for="cut">'+t('Fehlende Höhe','Height removed')+' <span id="removed"></span></label><input id="cut" type="range" min="0" max="100" step="1"><output id="remaining" for="cut"></output>'
    const slider=$('cut')
    slider.value=Math.round(fraction*100)
    function show(){
      $('removed').textContent=slider.value+' %'
      $('remaining').textContent=(100*(1-fraction**3)).toLocaleString(en?'en':'de',{maximumFractionDigits:2})+t(' % Volumen übrig','% of volume left')
    }
    slider.oninput=()=>{
      fraction=slider.valueAsNumber/100
      data.cut(fraction)
      show();update()
    }
    show()
  }
  if(entry?.id==='vessel'){
    const toggle=document.createElement('button')
    toggle.id='lid'
    const lift=open=>{
      toggle.textContent=open?t('Deckel senken','Lower lid'):t('Deckel anheben','Lift lid')
      toggle.setAttribute('aria-pressed',String(open))
      data.lid.position.y=open?data.lift:0
      update()
    }
    lift(false)
    toggle.onclick=()=>lift(!data.lid.position.y)
    extra.append(toggle)
  }
  $('sources').replaceChildren()
  for (const [href,title] of card.links){
    const a=document.createElement('a')
    a.href=href
    a.textContent=title+' ›'
    $('sources').append(a)
  }
}
function route(){
  const [key,id]=location.hash.slice(1).split('/')
  $('language').hash=location.hash
  if(!Object.hasOwn(chapters,key) && mode) return
  mode=Object.hasOwn(chapters,key)?key:'gizeh'
  if(data) scene.remove(data.group)
  if(!cache.has(mode)){
    const build={nil:nile,cheops,zawyet}[mode]||plateau
    cache.set(mode,build(T,en,mode,fraction))
  }
  data=cache.get(mode)
  scene.add(data.group)
  if(data.lid) data.lid.position.y=0
  entry=data.pins.find(p=>p.id===id && !p.measure)
  if(data.mirror) {
    data.mirror.visible=id==='spiegel'
    if(data.mirror.visible) entry={id}
  }
  for(const a of document.querySelectorAll('[data-scene]')) {
    if(mode===a.dataset.scene) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  copy()
  buildPins()
  resize()
  home()
  if(key && Object.hasOwn(chapters,key) && !document.body.classList.contains('big') &&
    ($('welt').getBoundingClientRect().top<0 || stage.getBoundingClientRect().bottom>innerHeight)) $('welt').scrollIntoView()
}
$('station').onchange=e=>go(e.target.value)
$('scale').append(document.createElement('b'))
addEventListener('hashchange',route)
route()
new ResizeObserver(resize).observe(stage)

function zoom(f){
  distance=clamp(distance*f,data.distance/250,data.distance*5)
  update()
}
function rotate(x,y){
  yaw-=x
  pitch=clamp(pitch+y,.025,Math.PI/2-.0001)
  update()
}
function pan(x,y){
  const u=distance*2*tan/H
  target.x-=u*(x*Math.cos(yaw)+y*Math.sin(yaw))
  target.z+=u*(x*Math.sin(yaw)-y*Math.cos(yaw))
  update()
}
function toggleSize(){
  const big=document.body.classList.toggle('big')
  $('expand').setAttribute('aria-pressed',String(big))
  for(const node of document.querySelectorAll('header,.intro,.help,#reise,footer')) node.inert=big
  if(!big) $('welt').scrollIntoView({block:'nearest'})
}
$('closer').onclick=()=>zoom(.75)
$('further').onclick=()=>zoom(4/3)
$('reset').onclick=()=>go(mode)
$('north').onclick=()=>home(true)
$('expand').onclick=toggleSize
addEventListener('keydown',e=>{if(e.key==='Escape' && document.body.classList.contains('big')) toggleSize()})
canvas.onkeydown=e=>{
  const action={ArrowLeft:()=>rotate(.13,0),ArrowRight:()=>rotate(-.13,0),ArrowUp:()=>rotate(0,.1),
    ArrowDown:()=>rotate(0,-.1),'+':()=>zoom(.8),'=':()=>zoom(.8),'-':()=>zoom(1.25),Home:()=>go(mode)}[e.key]
  if(action) {e.preventDefault();action()}
}
canvas.addEventListener('wheel',e=>{
  if(document.activeElement!==canvas && !document.body.classList.contains('big')) return
  e.preventDefault()
  zoom(Math.exp(clamp(e.deltaY,-150,150)*.002))
},{passive:false})
const fingers=new Map()
const spread=([a,b])=>Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY))
canvas.onpointerdown=e=>{
  canvas.focus({preventScroll:true})
  canvas.setPointerCapture(e.pointerId)
  fingers.set(e.pointerId,e)
}
canvas.onpointermove=e=>{
  const prev=fingers.get(e.pointerId)
  if(!prev) return
  const dx=e.clientX-prev.clientX,dy=e.clientY-prev.clientY
  const before=fingers.size===2?spread([...fingers.values()]):0
  fingers.set(e.pointerId,e)
  if(before) {zoom(before/spread([...fingers.values()]));pan(dx/2,dy/2)}
  else if(e.shiftKey||e.buttons===2) pan(dx,dy)
  else rotate(dx*.007,dy*.006)
}
canvas.oncontextmenu=e=>e.preventDefault()
canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=e=>fingers.delete(e.pointerId)
