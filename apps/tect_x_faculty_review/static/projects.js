"use strict";
// No browser persistence or HTML injection. Every render uses the active
// session, project and request generation; the server remains authoritative.
const el=id=>document.getElementById(id);
const api="/api/research/v2";
const slug=/^[a-z][a-z0-9-]{0,47}$/;
const record=/^[0-9a-f]{64}$/;
const account=/^[1-9][0-9]{0,18}$/;
let epoch=0, session=null, nextPage=null, nextAccounts=null, busy=false;
const lanes=new Map();
function node(tag,text){const n=document.createElement(tag);n.textContent=String(text??"");return n;}
function button(text,action){const b=node("button",text);b.type="button";b.className="btn outline small";b.addEventListener("click",action);return b;}
function message(text){el("workspace-status").textContent=text;}
function clearData(){el("data").replaceChildren();el("detail").replaceChildren();nextPage=null;el("next-page").disabled=true;}
function clearAccounts(){el("accounts").replaceChildren();nextAccounts=null;el("next-accounts").disabled=true;}
function cancel(lane){lanes.get(lane)?.abort();lanes.delete(lane);}
function invalidate(){epoch++;for(const lane of [...lanes.keys()])cancel(lane);clearData();clearAccounts();session=null;busy=false;el("research-panel").hidden=true;el("admin-panel").hidden=true;el("project").replaceChildren();el("admin-project").replaceChildren();}
function begin(lane){cancel(lane);const c=new AbortController();lanes.set(lane,c);return {epoch,lane,signal:c.signal};}
function active(t){return t.epoch===epoch&&lanes.get(t.lane)?.signal===t.signal&&!t.signal.aborted;}
async function read(url,t,options={}){const r=await fetch(url,{...options,cache:"no-store",credentials:"same-origin",signal:t.signal});if(!r.ok)throw Error("request unavailable");return r.json();}
async function me(t){const m=await read("/api/me",t);if(!m.signed_in||m.research_mode!=="projects"||!m.user||typeof m.csrf!=="string")throw Error("session unavailable");return m;}
function same(a,b){return a&&b&&a.user.id===b.user.id&&a.user.role===b.user.role&&a.csrf===b.csrf;}
async function guard(t){const m=await me(t);if(!active(t)||!same(m,session))throw Error("session changed");}
function options(select,ids,prior){select.replaceChildren(...ids.map(id=>{const o=node("option",id);o.value=id;return o;}));if(ids.includes(prior))select.value=prior;}
function fail(t){if(active(t)){invalidate();message("Access changed or unavailable. Refresh access or sign in again.");}}
async function refresh(){
 const old=el("project").value,oldAdmin=el("admin-project").value;
 invalidate();const t=begin("refresh");message("Checking current access…");
 try{
  const m=await me(t), list=await read(api+"/projects",t);
  const ids=list.projects.map(x=>x.id);if(!ids.every(x=>typeof x==="string"&&slug.test(x)))throw Error();
  let adminIds=[];
  if(m.user.role==="admin"){const a=await read(api+"/admin/projects",t);adminIds=a.projects;if(!adminIds.every(x=>typeof x==="string"&&slug.test(x)))throw Error();}
  const current=await me(t);if(!active(t)||!same(m,current))throw Error();
  session=m;options(el("project"),ids,old);options(el("admin-project"),adminIds,oldAdmin);
  el("research-panel").hidden=!ids.length;el("admin-panel").hidden=m.user.role!=="admin";
  message(ids.length?"Project access loaded.":"No project read memberships. Ask an administrator for access.");
  // Independent lanes avoid cross-panel races; invalidation cancels both.
  await Promise.all([ids.length?loadView():null,adminIds.length?loadAccounts():null]);
 }catch(e){fail(t);}
}
function row(parent,label,value){const p=node("p",label+": "+String(value??"Not available"));parent.append(p);}
async function loadView(cursor=null,detailId=null){
 const project=el("project").value,view=el("view").value;
 if(busy||!session||!slug.test(project)||!["status","history","evidence","agenda"].includes(view))return;
 const t=begin("research");clearData();
 try{
  let url=api+"/projects/"+encodeURIComponent(project)+"/"+view;
  if(detailId!==null){if(view!=="evidence"||!record.test(detailId))throw Error();url+="/"+detailId;}
  else if(cursor!==null){url+="?after="+encodeURIComponent(cursor);}
  const d=await read(url,t);await guard(t);
  if(!active(t)||el("project").value!==project||el("view").value!==view||d.project_id!==project)return;
  const target=el("data");target.append(node("h3",project+" · "+view));
  if(detailId!==null){
   const r=d.record;row(target,"Record",r.record_id);row(target,"Goal",r.goal_id);
   row(target,"Profile",r.profile);row(target,"Direct quarantine",r.directly_quarantined);
   row(target,"Content identity matches",d.content_identity_matches);
   row(target,"Direct dependency index matches",d.direct_dependency_index_matches);
   row(target,"Fresh replay",d.fresh_kernel_replay);
   row(target,"Transitive dependencies checked",d.transitive_dependencies_checked);
   for(const dep of d.direct_dependencies){const item=node("div","");row(item,"Dependency",dep.record_id);row(item,"Present",dep.present);row(item,"Direct quarantine",dep.directly_quarantined);if(dep.present&&record.test(dep.record_id))item.append(button("Inspect dependency",()=>loadView(null,dep.record_id)));target.append(item);}
   target.append(button("Back to evidence list",()=>loadView()));
  }else if(view==="status"){
   for(const [key,value] of Object.entries(d.counts))row(target,key.replaceAll("_"," "),value);
  }else if(view==="agenda"){
   row(target,"Scope","Scheduling metadata only; exact prerequisite replay and operator approval required.");
   if(!d.initialized)row(target,"Agenda","Not initialized");
   if(d.initialized&&!d.jobs.length)row(target,"Agenda","No stored jobs");
   row(target,"Advisory candidates",d.candidate_order.length);
   for(const item of d.jobs){const card=node("div","");row(card,"Job",item.job_id);row(card,"Track / gap",item.track+" / "+item.gap);row(card,"Attempts",item.attempts);row(card,"Pointer",item.pointer_state);row(card,"Advisory state",item.advisory_state);row(card,"Prerequisite jobs",item.dependencies.join(", ")||"None");row(card,"Metadata blockers",item.blocking_dependencies.join(", ")||"None");target.append(card);}
   row(target,"Proposed order",d.candidate_order.join(", ")||"None");
  }else if(view==="history"){
   if(!d.history_initialized)row(target,"Journal","Not initialized");
   if(!d.events.length&&d.history_initialized)row(target,"Journal","No events on this page");
   for(const e of d.events){const item=node("div","");row(item,"Sequence",e.sequence);row(item,"Claim",e.claim);row(item,"Direction / method",e.direction+" / "+e.method);row(item,"Stored outcome",e.stored_outcome);row(item,"Root reference",e.root_reference);row(item,"Elapsed seconds",e.elapsed_seconds);target.append(item);}
  }else{
   if(!d.initialized)row(target,"Evidence","Not initialized");
   if(!d.records.length&&d.initialized)row(target,"Evidence","No records on this page");
   for(const r of d.records){const item=node("div","");row(item,"Record",r.record_id);row(item,"Profile",r.profile);row(item,"Direct quarantine",r.directly_quarantined);if(record.test(r.record_id))item.append(button("Inspect record",()=>loadView(null,r.record_id)));target.append(item);}
  }
  if(typeof d.next_after==="string"){nextPage=d.next_after;el("next-page").disabled=false;}
 }catch(e){fail(t);}
}
async function loadAccounts(cursor=null){
 const project=el("admin-project").value;
 if(busy||!session||session.user.role!=="admin"||!slug.test(project))return;
 const t=begin("accounts");clearAccounts();
 try{
  const d=await read(api+"/admin/projects/"+encodeURIComponent(project)+"/members"+(cursor===null?"":"?after="+encodeURIComponent(cursor)),t);
  await guard(t);if(!active(t)||el("admin-project").value!==project||d.project_id!==project)return;
  for(const a of d.accounts){
   if(!account.test(a.user_id))throw Error();
   const item=node("div","");row(item,a.name+" · "+a.role,"Account "+a.user_id+" · "+a.membership);
   const grant=a.membership!=="granted";
   item.append(button(grant?"Grant read access":"Revoke read access",()=>change(project,a.user_id,grant)));
   if(a.membership==="stale")item.append(button("Remove stale grant",()=>change(project,a.user_id,false)));
   el("accounts").append(item);
  }
  if(typeof d.next_after==="string"){nextAccounts=d.next_after;el("next-accounts").disabled=false;}
 }catch(e){fail(t);}
}
async function change(project,user,grant){
 if(busy||!session||session.user.role!=="admin"||el("admin-project").value!==project||!slug.test(project)||!account.test(user))return;
 if(!window.confirm((grant?"Grant":"Revoke")+" read access for account "+user+" in "+project+"?"))return;
 busy=true;cancel("research");cancel("accounts");cancel("refresh");
 const t=begin("mutation");clearData();clearAccounts();
 try{
  await guard(t);
  await read(api+"/projects/"+encodeURIComponent(project)+"/members/"+user+"/"+(grant?"grant":"revoke"),t,{method:"POST",headers:{"X-CSRF-Token":session.csrf}});
  if(active(t))await refresh();
 }catch(e){fail(t);}
}
el("refresh-projects").addEventListener("click",()=>{if(!busy)refresh();});
el("project").addEventListener("change",()=>loadView());
el("view").addEventListener("change",()=>loadView());
el("next-page").addEventListener("click",()=>{if(nextPage!==null)loadView(nextPage);});
el("admin-project").addEventListener("change",loadAccounts.bind(null,null));
el("next-accounts").addEventListener("click",()=>{if(nextAccounts!==null)loadAccounts(nextAccounts);});
window.addEventListener("pagehide",invalidate);
window.addEventListener("pageshow",e=>{if(e.persisted)refresh();});
document.addEventListener("visibilitychange",()=>{if(document.hidden)invalidate();else refresh();});
refresh();
