"use strict";
const byId=id=>document.getElementById(id);
const history=[];
let generation=0;
let controller=null;
const input=byId("problem");
function previewNotation(){
 const preview=byId("notation-preview"), status=byId("notation-status");
 preview.replaceChildren();
 if(!input.value.trim()){
  preview.textContent="No expression yet.";status.textContent="Enter an expression to preview.";return;
 }
 try{
  const ast=MathNotation.parse(input.value);
  preview.append(MathNotation.render(ast,document));
  status.textContent=MathNotation.solverSupported(input.value)
   ?"Notation valid. Native linear solver available."
   :"Notation valid. Preview only — this expression is outside the native solver's scope.";
 }catch(error){
  preview.textContent="Preview unavailable.";status.textContent="Incomplete or unsupported notation: "+error.message;
 }
}
input.addEventListener("input",()=>{
 generation++;if(controller)controller.abort();controller=null;
 byId("solve").disabled=false;byId("result").textContent="No result yet.";
 byId("status").textContent="Ready.";previewNotation();
});
for(const button of document.querySelectorAll("[data-insert]")){
 button.addEventListener("click",()=>{
  const start=input.selectionStart,end=input.selectionEnd,selected=input.value.slice(start,end);
  const kind=button.dataset.insert;
  const forms={fraction:["("+(selected||"a")+")/(b)",selected?selected.length+4:1],
   power:["("+(selected||"x")+")^(2)",selected?selected.length+4:1],
   root:["sqrt("+(selected||"x")+")",5],matrix:["[1,2;3,4]",1]};
  const [value,offset]=forms[kind]||[kind,kind.length];
  if(input.value.length-(end-start)+value.length>512)return;
  input.setRangeText(value,start,end,"end");
  input.focus();
  if(forms[kind])input.setSelectionRange(start+offset,start+offset+1);
  input.dispatchEvent(new Event("input",{bubbles:true}));
 });
}
previewNotation();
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
 history.length=0;showHistory();byId("problem").value="";previewNotation();
 byId("result").textContent="No result yet.";byId("status").textContent="Workspace cleared.";
 byId("solve").disabled=false;if(!document.hidden)byId("problem").focus();
 byId("privacy-status").textContent="Workspace data cleared. Already submitted processing may finish.";
});
byId("privacy-clear").addEventListener("click",()=>byId("clear").click());
window.addEventListener("pagehide",()=>byId("clear").click());
window.addEventListener("pageshow",event=>{if(event.persisted)byId("clear").click();});
byId("solve-form").addEventListener("submit",async event=>{
 event.preventDefault();
 const problem=byId("problem").value.trim();
 if(!problem)return;
 if(!MathNotation.solverSupported(problem)){
  byId("status").textContent="Unable to solve.";byId("result").textContent="Unsupported problem — notation preview is not a verified solution.";return;
 }
 if(controller)controller.abort();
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
