'use strict';
const base='/api/research/v1/evidence';
const records=document.getElementById('records');
const detail=document.getElementById('detail');
const listStatus=document.getElementById('list-status');
const detailStatus=document.getElementById('detail-status');
const reload=document.getElementById('reload');
const next=document.getElementById('next');
let cursor=null, detailGeneration=0;
const isId=s=>typeof s==='string'&&/^[0-9a-f]{64}$/.test(s);
function line(parent,label,value){
  const p=document.createElement('p');
  p.style.overflowWrap='anywhere';
  const strong=document.createElement('strong');
  strong.textContent=label+': ';
  p.append(strong,document.createTextNode(String(value??'Not recorded')));
  parent.append(p);
}
function linkRecord(parent,id,label){
  const button=document.createElement('button');
  button.className='btn outline small';
  button.style.overflowWrap='anywhere';
  button.textContent=label;
  button.disabled=!isId(id);
  button.addEventListener('click',()=>showDetail(id));
  parent.append(button);
}
async function read(url){
  const response=await fetch(url,{credentials:'same-origin',cache:'no-store'});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response.json();
}
function metadata(parent,r){
  line(parent,'Record ID',r.record_id);
  line(parent,'Stored goal ID',r.goal_id);
  line(parent,'Profile',r.profile);
  line(parent,'Direct quarantine',r.directly_quarantined?'Recorded':'Not recorded (not clearance)');
}
async function page(after=''){
  reload.disabled=true;next.disabled=true;cursor=null;
  records.replaceChildren();listStatus.textContent='Loading stored records…';
  try{
    const data=await read(base+'?limit=25&after='+encodeURIComponent(after));
    if(data.version!=='theorem-evidence-list/v1'||!Array.isArray(data.records))throw Error('Unexpected evidence format');
    listStatus.textContent=!data.initialized?'Theorem memory not initialized.':data.records.length?'Record ID order; not chronological.':'No stored records on this page.';
    for(const r of data.records){
      const card=document.createElement('article');card.className='card';
      metadata(card,r);linkRecord(card,r.record_id,'Inspect direct references');
      records.append(card);
    }
    cursor=isId(data.next_after)?data.next_after:null;
  }catch(err){listStatus.textContent='Evidence unavailable: '+err.message;}
  finally{reload.disabled=false;next.disabled=cursor===null;}
}
async function showDetail(id){
  if(!isId(id))return;
  const generation=++detailGeneration;
  detail.replaceChildren();detailStatus.textContent='Loading direct references…';
  try{
    const data=await read(base+'/'+encodeURIComponent(id));
    if(generation!==detailGeneration)return;
    if(data.version!=='theorem-evidence-detail/v1'||data.record.record_id!==id)throw Error('Unexpected evidence format');
    detailStatus.textContent='Stored identity checked; no mathematical replay.';
    metadata(detail,data.record);
    line(detail,'Content identity matches',data.content_identity_matches);
    line(detail,'Recipe kind',data.recipe_kind);
    line(detail,'Direct dependency index matches',data.direct_dependency_index_matches);
    if(!data.direct_dependency_index_matches){
      line(detail,'Indexed dependency IDs',data.indexed_dependency_ids.join(', '));
    }
    for(const dep of data.direct_dependencies){
      const card=document.createElement('article');card.className='card';
      line(card,'Referenced record',dep.record_id);
      line(card,'Stored reference present',dep.present);
      line(card,'Direct quarantine',dep.directly_quarantined===null?'Unknown':dep.directly_quarantined?'Recorded':'Not recorded (not clearance)');
      if(dep.present)linkRecord(card,dep.record_id,'Inspect referenced record');
      detail.append(card);
    }
    if(!data.direct_dependencies.length)line(detail,'Direct dependencies','None stored');
    addReplayPlan(id, generation);
  }catch(err){if(generation===detailGeneration)detailStatus.textContent='Evidence unavailable: '+err.message;}
}
reload.addEventListener('click',()=>{++detailGeneration;detail.replaceChildren();detailStatus.textContent='Choose a stored record.';page();});
next.addEventListener('click',()=>{if(cursor)page(cursor);});
page();

/* Request creation only. No execution, proof admission, or receipt import. */
function addReplayPlan(id,generation){
  const section=document.createElement('section');section.className='card';detail.append(section);
  line(section,'Replay','Creates a request for an explicit local operator run. No proof execution starts.');
  const button=document.createElement('button');button.type='button';button.className='btn outline';
  button.textContent='Download local replay request';section.append(button);
  const status=document.createElement('p');status.setAttribute('role','status');section.append(status);
  button.addEventListener('click',async()=>{
    if(generation!==detailGeneration)return;
    button.disabled=true;status.textContent='Preparing request…';
    try{
      const me=await read('/api/me');
      if(generation!==detailGeneration)return;
      if(!me.signed_in||me.user?.role!=='admin'||!me.csrf)throw Error('Administrator sign-in required');
      const res=await fetch('/api/research/v1/replay-requests/'+encodeURIComponent(id),{
        method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':me.csrf}});
      if(!res.ok)throw Error('HTTP '+res.status);
      const data=await res.json();
      if(generation!==detailGeneration)return;
      if(data.execution_started!==false||data.operator_approval_required!==true||
         data.request?.body?.record_id!==id||!isId(data.request?.request_id))throw Error('Unexpected plan');
      const url=URL.createObjectURL(new Blob([JSON.stringify(data.request,null,2)+'\n'],{type:'application/json'}));
      const link=document.createElement('a');link.href=url;link.download='mathos-replay-request-'+id.slice(0,12)+'.json';
      section.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
      status.textContent='Request created. Run only with explicit local operator approval; no execution has started.';
    }catch(err){if(generation===detailGeneration)status.textContent='Request unavailable: '+err.message;}
    finally{if(generation===detailGeneration)button.disabled=false;}
  });
}
