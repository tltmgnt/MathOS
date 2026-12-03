"use strict";
const WorkspacePractice=(()=>{
 const skills=["isolate","divide","signed","fraction","classify"];
 const labels=["Isolate x","Divide by coefficient","Signed coefficients","Exact fractions","Zero coefficients"];
 const patterns=["none","possible-sign-error","possible-missed-division","possible-missed-constant","constant-comparison","other-incorrect"];
 function model(){
  let index=0,level=0,streak=0,active=false,assisted=false,attempts=0,correct=0,counts={};
  const progress=skills.map(skill=>({skill,attempts:0,correct:0,unassisted:0,mastery:false}));
  return {
   current(){return level<skills.length&&index<60?{skill:skills[level],index}:null;},
   begin(){if(active||!this.current())return false;active=true;assisted=false;return true;},
   hint(){if(active)assisted=true;},
   record(result){
    if(!active||!result||result.skill!==skills[level]||result.index!==index||typeof result.correct!=="boolean"||!patterns.includes(result.pattern)||(result.correct!==(result.pattern==="none")))throw Error("Unexpected practice result");
    const row=progress[level];attempts++;row.attempts++;
    if(result.correct){correct++;row.correct++;if(!assisted){row.unassisted++;streak++;}else streak=0;}
    else {streak=0;counts[result.pattern]=(counts[result.pattern]||0)+1;}
    active=false;index++;
    if(streak>=3){row.mastery=true;level++;streak=0;}
   },
   state(){return {attempts,correct,level,index,streak,active,assisted,complete:level===skills.length,exhausted:index>=60,progress:progress.map(r=>({...r})),patterns:{...counts}};}
  };
 }
 function mount(doc){
  const by=id=>doc.getElementById(id),status=by("practice-status"),question=by("practice-question"),answer=by("practice-answer"),summary=by("practice-summary"),
    next=by("practice-next"),hint=by("practice-hint"),grade=by("practice-grade");
  let m=model(),generation=0,controller=null,busy=false,problem="";
  function render(){
   const s=m.state();
   summary.replaceChildren();
   for(const [i,row] of s.progress.entries()){
    const li=doc.createElement("li");li.textContent=labels[i]+": "+row.correct+"/"+row.attempts+" correct"+(row.mastery?" — practice target reached":"");summary.append(li);
   }
   const notes=by("practice-patterns");notes.replaceChildren();
   for(const [key,count] of Object.entries(s.patterns)){
    const li=doc.createElement("li");li.textContent=key.replaceAll("-"," ")+": "+count;notes.append(li);
   }
   next.disabled=busy||s.active||s.complete||s.exhausted;hint.disabled=busy||!s.active||s.assisted;grade.disabled=busy||!s.active;
   by("practice-streak").textContent="Current unassisted correct streak: "+s.streak+"/3.";
  }
  function reset(){
   generation++;if(controller)controller.abort();controller=null;busy=false;m=model();problem="";
   answer.value="";question.textContent="No practice question yet.";status.textContent="Start a private practice session.";render();
  }
  async function request(action,extra={}){
   const current=m.current();if(!current||busy)return;
   busy=true;const id=++generation;controller=new AbortController();render();
   status.textContent="Checking locally…";
   try{
    const response=await fetch("/api/practice",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,...current,...extra}),signal:controller.signal});
    const result=await response.json();if(id!==generation)return;
    if(!response.ok||result.action!==action||result.skill!==current.skill||result.index!==current.index||typeof result.problem!=="string")throw Error("Practice unavailable");
    if(action==="exercise"){
     if(!m.begin())throw Error("Unexpected exercise");
     problem=result.problem;question.textContent=problem;answer.value="";status.textContent=labels[m.state().level]+": solve without hints if you can.";answer.focus();
    }else{
     if(result.problem!==problem||typeof result.message!=="string")throw Error("Mismatched practice result");
     if(action==="hint"){m.hint();status.textContent=result.message+" Assisted attempt: does not count toward the streak.";}
     else{
      m.record(result);answer.value="";
      const s=m.state();status.textContent=result.message+(s.complete?" All five practice targets reached.":s.exhausted?" Session limit reached.":s.level>skills.indexOf(current.skill)?" Next skill unlocked.":" Choose next exercise.");
     }
    }
   }catch(error){if(id===generation)status.textContent="Practice unavailable or answer format invalid. Try again.";}
   finally{if(id===generation){controller=null;busy=false;render();}}
  }
  next.addEventListener("click",()=>{if(!m.state().active)request("exercise");});
  hint.addEventListener("click",()=>{if(m.state().active&&!m.state().assisted)request("hint");});
  grade.addEventListener("click",()=>{if(m.state().active&&answer.value.trim())request("grade",{answer:answer.value.trim()});});
  by("practice-reset").addEventListener("click",reset);by("clear").addEventListener("click",reset);
  reset();
 }
 return Object.freeze({model,mount});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=WorkspacePractice;
else WorkspacePractice.mount(document);
