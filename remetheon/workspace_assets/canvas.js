"use strict";
const WorkspaceCanvas=(()=>{
 const W=960,H=540,MAX_STROKES=100,MAX_POINTS=1000;
 function point(x,y){
  if(!Number.isFinite(x)||!Number.isFinite(y))throw Error("Invalid coordinate");
  return {x:Math.max(0,Math.min(W,Math.round(x))),y:Math.max(0,Math.min(H,Math.round(y)))};
 }
 function region(a,b){
  const p=point(a.x,a.y),q=point(b.x,b.y);
  return {x:Math.min(p.x,q.x),y:Math.min(p.y,q.y),w:Math.abs(p.x-q.x),h:Math.abs(p.y-q.y)};
 }
 function validRegion(r){return r&&[r.x,r.y,r.w,r.h].every(Number.isInteger)&&r.x>=0&&r.y>=0&&r.w>=8&&r.h>=8&&r.x+r.w<=W&&r.y+r.h<=H;}
 function model(){
  let strokes=[],redo=[],active=null;
  return {
   begin(p,color,width){
    if(active||strokes.length>=MAX_STROKES||!["#172033","#2563eb","#b91c1c"].includes(color)||![2,4,8].includes(width))return false;
    active={color,width,points:[point(p.x,p.y)]};return true;
   },
   add(p){if(active&&active.points.length<MAX_POINTS)active.points.push(point(p.x,p.y));},
   finish(){if(!active)return false;strokes.push(active);active=null;redo=[];return true;},
   cancel(){active=null;},
   undo(){active=null;if(strokes.length)redo.push(strokes.pop());},
   redo(){active=null;if(redo.length)strokes.push(redo.pop());},
   clear(){strokes=[];redo=[];active=null;},
   state(){return {strokes:strokes.concat(active?[active]:[]),undo:strokes.length,redo:redo.length,active:!!active};}
  };
 }
 function mount(doc){
  const by=id=>doc.getElementById(id),canvas=by("scratch-canvas"),ctx=canvas.getContext("2d");
  if(!ctx){by("scratch-status").textContent="Canvas unavailable; use typed notation.";return;}
  const m=model(),status=by("scratch-status"),selection=by("scratch-selection"),ocr=by("scratch-ocr");
  let mode="draw",anchor=null,selected=null,pointer=null,background=null,generation=0,loading=false;
  function redraw(){
   ctx.fillStyle="#ffffff";ctx.fillRect(0,0,W,H);
   if(background)ctx.drawImage(background,0,0,W,H);
   const state=m.state();
   for(const stroke of state.strokes){
    ctx.strokeStyle=stroke.color;ctx.fillStyle=stroke.color;ctx.lineWidth=stroke.width;ctx.lineCap="round";ctx.lineJoin="round";
    const p=stroke.points[0];
    if(stroke.points.length===1){ctx.beginPath();ctx.arc(p.x,p.y,stroke.width/2,0,2*Math.PI);ctx.fill();continue;}
    ctx.beginPath();ctx.moveTo(p.x,p.y);for(const q of stroke.points.slice(1))ctx.lineTo(q.x,q.y);ctx.stroke();
   }
   by("scratch-undo").disabled=!state.undo;by("scratch-redo").disabled=!state.redo;
  }
  function select(r){
   selected=validRegion(r)?r:null;
   selection.hidden=!selected;ocr.disabled=!selected||loading;
   if(selected){
    selection.style.left=(r.x/W*100)+"%";selection.style.top=(r.y/H*100)+"%";
    selection.style.width=(r.w/W*100)+"%";selection.style.height=(r.h/H*100)+"%";
    for(const k of ["x","y","w","h"])by("scratch-"+k).value=r[k];
   }
  }
  function coords(e){const r=canvas.getBoundingClientRect();return point((e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height);}
  function cancel(){m.cancel();anchor=null;if(pointer!==null&&canvas.hasPointerCapture(pointer))canvas.releasePointerCapture(pointer);pointer=null;redraw();}
  function reset(){
   generation++;loading=false;cancel();m.clear();background=null;select(null);by("scratch-file").value="";redraw();
   doc.dispatchEvent(new Event("workspace-crop-discard"));
   for(const [k,v] of Object.entries({x:0,y:0,w:W,h:H}))by("scratch-"+k).value=v;
   status.textContent="Scratchpad cleared.";
  }
  for(const id of ["draw","select"]){by("scratch-"+id).addEventListener("click",()=>{
   cancel();mode=id;by("scratch-draw").setAttribute("aria-pressed",String(id==="draw"));by("scratch-select").setAttribute("aria-pressed",String(id==="select"));
   status.textContent=id==="draw"?"Draw with a mouse, touch or pen.":"Drag a region or enter its coordinates.";
  });}
  canvas.addEventListener("pointerdown",e=>{
   if(loading||pointer!==null||e.button!==0)return;
   const p=coords(e);
   if(mode==="draw"){if(!m.begin(p,by("scratch-color").value,Number(by("scratch-width").value))){status.textContent="Stroke limit reached; undo or clear.";return;}}
   else {anchor=p;select(null);}
   pointer=e.pointerId;canvas.setPointerCapture(pointer);e.preventDefault();redraw();
  });
  canvas.addEventListener("pointermove",e=>{
   if(e.pointerId!==pointer)return;
   if(mode==="draw")m.add(coords(e));else if(anchor)select(region(anchor,coords(e)));
   redraw();
  });
  canvas.addEventListener("pointerup",e=>{
   if(e.pointerId!==pointer)return;
   if(mode==="draw"){m.add(coords(e));m.finish();}
   else if(anchor){select(region(anchor,coords(e)));status.textContent=selected?"Region selected. Review before OCR.":"Select a region at least 8 by 8 pixels.";}
   anchor=null;pointer=null;redraw();
  });
  for(const ev of ["pointercancel","lostpointercapture"])canvas.addEventListener(ev,e=>{if(e.pointerId===pointer)cancel();});
  by("scratch-undo").addEventListener("click",()=>{cancel();m.undo();redraw();});
  by("scratch-redo").addEventListener("click",()=>{cancel();m.redo();redraw();});
  by("scratch-clear").addEventListener("click",reset);by("clear").addEventListener("click",reset);
  by("scratch-set-region").addEventListener("click",()=>{
   const r=Object.fromEntries(["x","y","w","h"].map(k=>[k,Number(by("scratch-"+k).value)]));
   select(validRegion(r)?r:null);status.textContent=selected?"Region selected. Review before OCR.":"Invalid region coordinates.";
  });
  by("scratch-file").addEventListener("change",async()=>{
   const f=by("scratch-file").files[0];if(!f)return;
   const current=++generation;loading=false;cancel();select(null);doc.dispatchEvent(new Event("workspace-crop-discard"));
   if(!["image/png","image/jpeg"].includes(f.type)||f.size<1||f.size>2*1024*1024){by("scratch-file").value="";status.textContent="Choose a PNG or JPEG up to 2 MiB.";return;}
   loading=true;let bitmap;
   try{
    bitmap=await createImageBitmap(f);
    if(current!==generation)return;
    if(bitmap.width>3000||bitmap.height>3000||bitmap.width*bitmap.height>4000000)throw Error("Image too large");
    const base=doc.createElement("canvas");base.width=W;base.height=H;
    const b=base.getContext("2d"),scale=Math.min(W/bitmap.width,H/bitmap.height);
    b.fillStyle="#fff";b.fillRect(0,0,W,H);b.drawImage(bitmap,(W-bitmap.width*scale)/2,(H-bitmap.height*scale)/2,bitmap.width*scale,bitmap.height*scale);
    background=base;m.clear();redraw();status.textContent="Image loaded in page memory. Select a region for printed-text OCR.";
   }catch(error){if(current===generation)status.textContent="Image could not be decoded or exceeds limits.";}
   finally{if(bitmap)bitmap.close();if(current===generation){loading=false;by("scratch-file").value="";}}
  });
  ocr.addEventListener("click",()=>{
   if(!validRegion(selected)||loading)return;
   cancel();const r={...selected},current=++generation;loading=true;ocr.disabled=true;
   const crop=doc.createElement("canvas");crop.width=r.w;crop.height=r.h;
   crop.getContext("2d").drawImage(canvas,r.x,r.y,r.w,r.h,0,0,r.w,r.h);
   crop.toBlob(blob=>{
    if(current!==generation)return;
    loading=false;ocr.disabled=!selected;
    if(!blob||blob.size>2*1024*1024){status.textContent="Crop exceeds OCR size limit.";return;}
    doc.dispatchEvent(new CustomEvent("workspace-crop-ready",{detail:blob}));
    status.textContent="Region staged in OCR panel. Choose Recognize locally to send it.";
   },"image/png");
  });
  redraw();select(null);
 }
 return Object.freeze({point,region,validRegion,model,mount});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=WorkspaceCanvas;
else WorkspaceCanvas.mount(document);
