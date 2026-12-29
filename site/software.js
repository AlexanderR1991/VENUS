// CPU path for the plateau scenes. Opaque faces use a reciprocal-depth buffer.
// The translucent section diagrams and rulers are vector overlays.
export function software(THREE, canvas) {
  const ctx=canvas.getContext('2d'), cache=new WeakMap(), vertices=[]
  const view=new THREE.Matrix4(), matrix=new THREE.Matrix4(), p=new THREE.Vector4()
  const color=new THREE.Color(), light=new THREE.Vector3(), a3=new THREE.Vector3(), b3=a3.clone(), c3=a3.clone()
  let w,h,ratio=1,scale,frame,rgb,depth,near,tex
  function setSize(width,height) {
    scale=Math.min(ratio,Math.sqrt(1000000/(width*height)))
    w=canvas.width=Math.max(1,Math.round(width*scale))
    h=canvas.height=Math.max(1,Math.round(height*scale))
    frame=ctx.createImageData(w,h)
    rgb=frame.data
    depth=new Float32Array(w*h)
  }
  function project(v,x,y,d,u,vv) {
    v.x=(1+x/d)*w/2; v.y=(1-y/d)*h/2
    v.d=d; v.q=1/d; v.u=u; v.v=vv
    return v
  }
  function cut(a,b) {
    const f=(near-a.d)/(b.d-a.d), t=f*b.d/near
    return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,d:near,q:1/near,
      u:a.u+(b.u-a.u)*f,v:a.v+(b.v-a.v)*f}
  }
  function fill(a,b,c,r,g,blue) {
    if (b.y<a.y) [a,b]=[b,a]
    if (c.y<b.y) [b,c]=[c,b]
    if (b.y<a.y) [a,b]=[b,a]
    const end=Math.min(h,Math.ceil(c.y)), dy=c.y-a.y, dx=c.x-a.x
    const det=(b.x-a.x)*dy-(b.y-a.y)*dx
    if (!det) return
    const dq=((b.q-a.q)*dy-(c.q-a.q)*(b.y-a.y))/det
    const du=((b.u-a.u)*dy-(c.u-a.u)*(b.y-a.y))/det
    const dv=((b.v-a.v)*dy-(c.v-a.v)*(b.y-a.y))/det
    for(let y=Math.max(0,Math.ceil(a.y)); y<end; y++) {
      const t=(y-a.y)/dy, x0=a.x+t*dx
      const x1=y<b.y ? a.x+(y-a.y)*(b.x-a.x)/(b.y-a.y) : b.x+(y-b.y)*(c.x-b.x)/(c.y-b.y)
      const left=Math.max(0,Math.ceil(Math.min(x0,x1))), right=Math.min(w,Math.ceil(Math.max(x0,x1)))
      let q=a.q+(c.q-a.q)*t+(left-x0)*dq
      let u=a.u+(c.u-a.u)*t+(left-x0)*du, v=a.v+(c.v-a.v)*t+(left-x0)*dv
      for(let i=y*w+left, last=y*w+right; i<last; i++,q+=dq,u+=du,v+=dv) {
        if (depth[i]>=q) continue
        depth[i]=q
        const k=i*4
        if(tex) {
          const s=4*((v|0)*tex.width+(u|0))
          rgb[k]=tex.data[s]; rgb[k+1]=tex.data[s+1]; rgb[k+2]=tex.data[s+2]
        } else { rgb[k]=r; rgb[k+1]=g; rgb[k+2]=blue }
        rgb[k+3]=255
      }
    }
  }
  function draw(obj) {
    const {geometry:g, material:m}=obj, {position,uv,color:colors}=g.attributes
    const index=g.index?.array, n=index?.length ?? position.count, img=m.map?.image
    matrix.multiplyMatrices(view,obj.matrixWorld)
    light.set(-.58,.78,.28).transformDirection(obj.matrixWorld.clone().invert())
    tex=null
    if (img?.getContext && uv) {
      if (!cache.has(img)) {
        const small=document.createElement('canvas'), ctx2=small.getContext('2d')
        small.width=Math.min(img.width,1120)
        small.height=Math.round(img.height*small.width/img.width)
        ctx2.drawImage(img,0,0,small.width,small.height)
        cache.set(img,ctx2.getImageData(0,0,small.width,small.height))
      }
      tex=cache.get(img)
    }
    for(let i=0;i<position.count;i++) {
      p.set(position.getX(i),position.getY(i),position.getZ(i),1).applyMatrix4(matrix)
      project(vertices[i]??={},p.x,p.y,p.w||1e-8,tex?uv.getX(i)*(tex.width-1):0,tex?(1-uv.getY(i))*(tex.height-1):0)
    }
    const overlay=!obj.isMesh || m.transparent, step=obj.isMesh?3:obj.isLineSegments?2:1
    if (overlay) {
      ctx.globalAlpha=m.opacity
      ctx.fillStyle=ctx.strokeStyle=m.color.getStyle()
      ctx.lineWidth=(m.linewidth||1)*scale
      ctx.setLineDash(m.isLineDashedMaterial?[5*scale,3*scale]:[])
      ctx.beginPath()
    }
    const end=Math.min(n,g.drawRange.start+g.drawRange.count)
    for(let i=g.drawRange.start;i<end;i+=step) {
      const ia=index?index[i]:i, ib=index?index[i+1]:i+1, ic=index?index[i+2]:i+2
      let a=vertices[ia], b=vertices[ib], c=vertices[ic]
      if (obj.isPoints) {
        const d=m.size*scale
        if(a.d>=near) ctx.fillRect(a.x-d/2,a.y-d/2,d,d)
      } else if (obj.isLine) {
        if(i+1>=end || (a.d<near && b.d<near)) continue
        if(a.d<near) a=cut(a,b)
        if(b.d<near) b=cut(b,a)
        const x=Math.round((a.x+b.x)/2), y=Math.round((a.y+b.y)/2)
        if (!obj.isLineSegments && x>=0 && x<w && y>=0 && y<h && depth[y*w+x]>(a.q+b.q)*.503) continue
        ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y)
      } else {
        if (a.d<near && b.d<near && c.d<near) continue
        let quad
        if(Math.min(a.d,b.d,c.d)<near) {
          // Rotate so a is behind the near plane and b is in front.
          while(a.d>=near || b.d<near) [a,b,c]=[b,c,a]
          if(c.d>=near) quad=cut(a,c)
          else c=cut(c,b)
          a=cut(a,b)
        }
        if (!quad && (Math.max(a.x,b.x,c.x)<0 || Math.min(a.x,b.x,c.x)>=w ||
          Math.max(a.y,b.y,c.y)<0 || Math.min(a.y,b.y,c.y)>=h)) continue
        if (overlay) {
          ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.lineTo(c.x,c.y)
          if (quad) ctx.lineTo(quad.x,quad.y)
          ctx.fill()
          continue
        }
        color.copy(m.color)
        if(colors && m.vertexColors) {
          a3.fromBufferAttribute(colors,ia).add(b3.fromBufferAttribute(colors,ib)).add(c3.fromBufferAttribute(colors,ic))
          color.r*=a3.x/3; color.g*=a3.y/3; color.b*=a3.z/3
        }
        if(!m.isMeshBasicMaterial) {
          a3.fromBufferAttribute(position,ia)
          b3.fromBufferAttribute(position,ib).sub(a3).cross(c3.fromBufferAttribute(position,ic).sub(a3)).normalize()
          const sign=(b.x-a.x)*(c.y-a.y)>(b.y-a.y)*(c.x-a.x)?-1:1
          color.multiplyScalar(.34+.87*Math.max(0,sign*b3.dot(light)))
        }
        color.convertLinearToSRGB()
        const r=color.r*255, green=color.g*255, blue=color.b*255
        fill(a,b,c,r,green,blue)
        if(quad) fill(a,c,quad,r,green,blue)
      }
    }
    if(obj.isLine) ctx.stroke()
  }
  function render(scene,camera) {
    scene.updateMatrixWorld(); camera.updateMatrixWorld()
    near=camera.near
    view.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
    rgb.fill(0); depth.fill(0)
    const overlays=[]
    scene.traverseVisible(obj=>{
      if(!obj.geometry || !obj.material?.visible) return
      if(obj.isMesh && !obj.material.transparent) draw(obj)
      else if(obj.isMesh || obj.isLine || obj.isPoints) overlays.push(obj)
    })
    ctx.putImageData(frame,0,0)
    overlays.sort((a,b)=>a.renderOrder-b.renderOrder).forEach(draw)
  }
  return {setSize,setPixelRatio(n){ratio=n},render}
}
