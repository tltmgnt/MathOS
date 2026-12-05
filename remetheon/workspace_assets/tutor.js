"use strict";
(() => {
 const by=id=>document.getElementById(id),input=by("problem"),status=by("tutor-status"),output=by("tutor-output");
 let generation=0,controller=null,level=1;
 const buttons=["tutor-hint","tutor-derive","tutor-alternative","tutor-check","tutor-why"].map(by);
 function reset(){
  generation++;if(controller)controller.abort();controller=null;level=1;
  output.replaceChildren();by("tutor-answer").value="";buttons.forEach(b=>b.disabled=false);
  status.textContent="Choose a hint or check your own answer.";
 }
 function paragraph(value){const p=document.createElement("p");p.textContent=value;output.append(p);}
 async function request(action,extra={}){
  const problem=input.value.trim();
  if(!MathNotation.solverSupported(problem)){status.textContent="Tutor supports integer-coefficient linear equations only.";return;}
  if(controller)controller.abort();
  const id=++generation;controller=new AbortController();buttons.forEach(b=>b.disabled=true);
  status.textContent="Preparing local guidance…";output.replaceChildren();
  try{
   const response=await fetch("/api/tutor",{method:"POST",headers:{"Content-Type":"application/json"},
     body:JSON.stringify({problem,action,...extra}),signal:controller.signal});
   const result=await response.json();if(id!==generation)return;
   if(!response.ok||result.action!==action||typeof result.message!=="string")throw Error("Tutor unavailable");
   paragraph(result.message);
   if(action==="hint"){level=Math.min(3,level+1);status.textContent="Hint "+result.level+" of 3.";return;}
   if(action==="check-answer"){status.textContent=result.correct===true?"Answer correct.":result.correct===false?"Try again.":"Answer check unavailable.";return;}
   if(action==="derive"||action==="alternative"){
    if(result.verification_status!=="verified"||!Array.isArray(result.steps)||result.steps.length>5)throw Error("Derivation unavailable");
    const list=document.createElement("ol");
    for(const step of result.steps){
     const li=document.createElement("li"),equation=document.createElement("div");
     try{equation.append(MathNotation.render(MathNotation.parse(step.equation),document));}
     catch(error){equation.textContent=step.equation;}
     const reason=document.createElement("p");reason.textContent=step.reason;li.append(equation,reason);list.append(li);
    }
    output.append(list);
    const evidence=document.createElement("pre");evidence.textContent=JSON.stringify(result.evidence,null,2);output.append(evidence);
    status.textContent="Exact arithmetic and native solver agree. Scoped verification only.";
   }else status.textContent="Follow-up explanation.";
  }catch(error){if(id===generation){output.replaceChildren();status.textContent="Guidance unavailable. Check the equation or answer format.";}}
  finally{if(id===generation){controller=null;buttons.forEach(b=>b.disabled=false);}}
 }
 by("tutor-hint").addEventListener("click",()=>request("hint",{level}));
 by("tutor-derive").addEventListener("click",()=>request("derive"));
 by("tutor-alternative").addEventListener("click",()=>request("alternative"));
 by("tutor-check").addEventListener("click",()=>request("check-answer",{answer:by("tutor-answer").value}));
 by("tutor-why").addEventListener("click",()=>request("why",{topic:by("tutor-topic").value}));
 input.addEventListener("input",reset);by("clear").addEventListener("click",reset);
})();
