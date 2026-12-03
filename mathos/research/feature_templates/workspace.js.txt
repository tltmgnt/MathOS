"use strict";
const byId=id=>document.getElementById(id);
const history=[];
let generation=0;
let controller=null;
function showHistory(){
 const list=byId("history");list.replaceChildren();
 for(const entry of history){
  const li=document.createElement("li");
  li.textContent=entry;
  list.append(li);
 }
}
byId("clear").addEventListener("click",()=>{
 generation++;if(controller)controller.abort();controller=null;
 history.length=0;showHistory();byId("problem").value="";
 byId("result").textContent="No result yet.";byId("status").textContent="Workspace cleared.";
 byId("solve").disabled=false;byId("problem").focus();
});
byId("solve-form").addEventListener("submit",async event=>{
 event.preventDefault();
 const problem=byId("problem").value.trim();
 if(!problem)return;
 const current=++generation;controller=new AbortController();
 byId("solve").disabled=true;byId("status").textContent="Solving…";
 byId("result").textContent="Waiting for local solver.";
 try{
  const response=await fetch("/api/solve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({problem}),signal:controller.signal});
  const result=await response.json();if(current!==generation)return;
  if(!response.ok)throw new Error("Unsupported or invalid problem.");
  byId("result").textContent=JSON.stringify(result,null,2);
  history.unshift(problem+" — "+String(result.verification_status));if(history.length>10)history.pop();showHistory();
  byId("status").textContent="Result received. Check verification status.";
 }catch(error){
  if(current===generation){byId("status").textContent="Unable to solve.";byId("result").textContent="Unsupported problem or local solver unavailable.";}
 }finally{
  if(current===generation){controller=null;byId("solve").disabled=false;}
 }
});
