"use strict";
(() => {
 const by=id=>document.getElementById(id),packet=by("evidence-packet"),status=by("evidence-status"),
       output=by("evidence-output"),create=by("evidence-create"),replay=by("evidence-replay");
 let generation=0,controller=null;
 function invalidate(clear=false){
  generation++;if(controller)controller.abort();controller=null;create.disabled=false;replay.disabled=false;
  output.replaceChildren();if(clear)packet.value="";
  status.textContent="Create from the current proof or paste a previously retained packet.";
 }
 packet.addEventListener("input",()=>invalidate());
 by("problem").addEventListener("input",()=>invalidate());
 by("proof-steps").addEventListener("input",()=>invalidate());
 by("clear").addEventListener("click",()=>invalidate(true));
 async function request(action){
  invalidate();let data;
  try{
   data=action==="create"?{action,proof:{problem:by("problem").value.trim(),steps:WorkspaceProof.parseSteps(by("proof-steps").value)}}:
      {action,packet:JSON.parse(packet.value)};
   if(JSON.stringify(data).length>16384)throw Error("Packet exceeds limits");
  }catch(error){status.textContent="Invalid proof or evidence packet.";return;}
  const id=++generation;controller=new AbortController();create.disabled=true;replay.disabled=true;
  status.textContent="Replaying exact local evidence…";
  try{
   const response=await fetch("/api/evidence",{method:"POST",headers:{"Content-Type":"application/json"},
       body:JSON.stringify(data),signal:controller.signal});
   const r=await response.json();if(id!==generation)return;
   if(!response.ok||r.integrity!=="consistent"||r.replay!=="matched-current-affine-verifier"||r.provenance!=="unattested")throw Error("Replay rejected");
   if(action==="create")packet.value=JSON.stringify(r.packet,null,2);
   const title=document.createElement("p");title.textContent="Proof status: "+r.result.status+". Integrity consistent; provenance unattested.";output.append(title);
   const pre=document.createElement("pre");pre.textContent=JSON.stringify(r.result,null,2);output.append(pre);
   status.textContent="Replay matched the current affine verifier. Not independent proof certification.";
  }catch(error){if(id===generation){output.replaceChildren();status.textContent="Evidence rejected or unavailable.";}}
  finally{if(id===generation){controller=null;create.disabled=false;replay.disabled=false;}}
 }
 create.addEventListener("click",()=>request("create"));
 replay.addEventListener("click",()=>request("replay"));
})();
