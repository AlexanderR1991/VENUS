import {orientation} from "./radar-orientation.mjs";
export {orientation};

// Distances in the map plane. Use the corrected FMAP grid, never the JPEG dimensions.
export const cellKm = .075;

export function scaleBar(span, {unit="km", panels=1, panel=0, suffix=""}={}) {
  if(!Number.isFinite(span) || span<=0) throw RangeError("Invalid image span");
  // A 1, 2 or 5 step occupying roughly one fifth of the visible panel.
  const target=span/5, decade=10**Math.floor(Math.log10(target));
  const step=[1,2,5,10].map(n=>n*decade).reduce((a,b)=>target<Math.sqrt(a*b)?a:b);
  const bar=document.createElement("span"), label=document.createElement("span");
  bar.className="radar-scale";
  bar.style.width=100*step/(span*panels)+"%";
  if(panel) bar.style.left="calc("+100*panel/panels+"% + var(--inset))";
  const metres=unit==="km" && step<1;
  const value=metres ? step*1000 : step;
  label.textContent=value.toLocaleString(document.documentElement.lang)+" "+(metres?"m":unit)+suffix;
  bar.append(label);
  return bar;
}

// Two 300 px crops side by side. Do not label an empty half.
export function detailScales(frame, view) {
  if(view) orientation(frame,view,0);
  frame.append(scaleBar(300*cellKm,{panels:2}));
  // A second swath can miss this crop. Conversely, a gap at the test point
  // can prevent correlation even though terrain is visible beside it.
  const img=frame.querySelector("img");
  function checkRight(){
    const canvas=document.createElement("canvas");
    canvas.width=canvas.height=48;
    const ctx=canvas.getContext("2d");
    if(!ctx) return;
    // Ignore the JPEG block adjoining the seam. This only controls the label.
    ctx.drawImage(img,304,0,296,300,0,0,48,48);
    const pixels=ctx.getImageData(0,0,48,48).data;
    if(pixels.some((v,i)=>i%4===0 && v>8)){
      frame.append(scaleBar(300*cellKm,{panels:2,panel:1}));
      if(view) orientation(frame,{centre:view.centre,side:view.side==="Left"?"Right":"Left"},1);
    }
  }
  if(img.complete && img.naturalWidth) checkRight();
  else img.addEventListener("load",checkRight,{once:true});
}

// A perspective view, an unregistered regional photo or a local file has no reliably
// calibrated ground span. Only use this with an image filling its parent.
export function pixelScale(img) {
  if(img.naturalWidth) img.parentElement.append(scaleBar(img.naturalWidth,{unit:"px"}));
}
