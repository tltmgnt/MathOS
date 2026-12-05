"use strict";
const WorkspaceProof = (() => {
 function parseSteps(text){
  if(typeof text!=="string"||text.length>3000)throw Error("Proof text exceeds limits.");
  const lines=text.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
  if(!lines.length||lines.length>12)throw Error("Enter one to twelve steps.");
  return lines.map((line,i)=>{
   const m=line.match(/^(simplify|swap|classify|add|subtract|multiply|divide)(?:\s+([+-]?\d+(?:\/[+-]?\d+)?))?\s*:\s*(.+)$/);
   if(!m)throw Error("Check the rule and colon on line "+(i+1)+".");
   const needs=["add","subtract","multiply","divide"].includes(m[1]);
   if(needs!==Boolean(m[2]))throw Error("Check the operand on line "+(i+1)+".");
   return {rule:m[1],equation:m[3],...(needs?{operand:m[2]}:{})};
  });
 }
 function mount(doc){
  const by=id=>doc.getElementById(id),input=by("problem"),steps=by("proof-steps"),
        status=by("proof-status"),out=by("proof-output"),submit=by("proof-check");
  let generation=0,controller=null;
  function invalidate(clear=false){
   generation++;if(controller)controller.abort();controller=null;
   out.replaceChildren();submit.disabled=false;
   if(clear)steps.value="";
   status.textContent="Enter steps with a rule and resulting equation.";
  }
  input.addEventListener("input",()=>invalidate(true));
  steps.addEventListener("input",()=>invalidate());
  by("clear").addEventListener("click",()=>invalidate(true));
  submit.addEventListener("click",async()=>{
   invalidate();let chain;
   try{chain=parseSteps(steps.value);if(!input.value.trim())throw Error("Enter the original equation first.");}
   catch(error){status.textContent=error.message;return;}
   const id=++generation;controller=new AbortController();submit.disabled=true;status.textContent="Checking declared steps…";
   try{
    const response=await fetch("/api/verify-steps",{method:"POST",headers:{"Content-Type":"application/json"},
       body:JSON.stringify({problem:input.value.trim(),steps:chain}),signal:controller.signal});
    const result=await response.json();if(id!==generation)return;
    if(!response.ok||result.schema!=="remetheon.affine-proof/1"||!Array.isArray(result.steps)||result.steps.length!==chain.length)throw Error("Unsupported proof");
    const list=doc.createElement("ol");
    for(const row of result.steps){
     const li=doc.createElement("li"),label=doc.createElement("strong");
     label.textContent="Step "+row.index+": "+row.status;li.append(label);
     const p=doc.createElement("p");p.textContent=row.reason||chain[row.index-1].equation;li.append(p);
     if(row.evidence){const detail=doc.createElement("details"),summary=doc.createElement("summary"),pre=doc.createElement("pre");
      summary.textContent="Exact arithmetic evidence";pre.textContent=JSON.stringify(row.evidence,null,2);detail.append(summary,pre);li.append(detail);}
     list.append(li);
    }
    out.append(list);
    status.textContent=result.status==="verified-complete"?"Complete proof verified within affine scope.":
      result.status==="verified-incomplete"?"Steps verified, but the solution is not yet isolated.":
      "First unverified step: "+result.first_unverified_step+". Later steps blocked.";
   }catch(error){if(id===generation){out.replaceChildren();status.textContent="Proof unavailable. Check syntax and supported scope.";}}
   finally{if(id===generation){controller=null;submit.disabled=false;}}
  });
 }
 return Object.freeze({parseSteps,mount});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=WorkspaceProof;
else WorkspaceProof.mount(document);
