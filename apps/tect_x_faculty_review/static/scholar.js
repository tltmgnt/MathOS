'use strict';
const uri='/api/scholar/v1/course';
const statusNode=document.getElementById('status');
const lessons=document.getElementById('lessons');
const reload=document.getElementById('reload');
let busy=false, viewerId=null;
function node(tag,text,parent){
  const el=document.createElement(tag);
  el.textContent=String(text??'');
  parent.append(el);
  return el;
}
async function request(url,options={}){
  const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response.json();
}
function render(data){
  if(data.version!=='scholar-course/v1'||!Array.isArray(data.lessons))throw Error('Unexpected course format');
  viewerId=data.viewer_id;
  lessons.replaceChildren();
  statusNode.textContent=data.completed_available_lessons+' of '+data.available_lessons+
    ' available lessons marked complete · '+data.total_lessons+' planned.';
  for(const lesson of data.lessons){
    const card=document.createElement('article');card.className='card';card.style.margin='12px 0';
    node('h2','Week '+lesson.week_number+' · '+lesson.meeting+' — '+(lesson.title||'Lesson not available'),card);
    if(!lesson.available){
      node('p','Not released for Scholar study. Editorial status: '+lesson.editorial_status,card);
    }else{
      const c=lesson.content;
      node('p','Teaching-approved round '+lesson.round+' · educational use only',card);
      node('h3','Learning objective',card);node('p',c.goal,card);
      const excerpt=node('p',c.body,card);excerpt.style.whiteSpace='pre-wrap';
      node('p','Source heading: '+c.source_section,card);
      node('p','The plain-text excerpt may omit equations; consult the original DOCX for formulas.',card);
      if(c.companion_exercise){
        const exercise=document.createElement('details');card.append(exercise);
        node('summary','Companion exercise '+c.companion_exercise.id+' — separate, not covered by lesson approval',exercise);
        const text=node('p',c.companion_exercise.text,exercise);text.style.whiteSpace='pre-wrap';
        node('p','Source: '+c.companion_exercise.source,exercise);
      }else node('p','Companion exercise not available.',card);
      const button=node('button',lesson.completed?'Undo my completion':'Mark as studied',card);
      button.className='btn outline';button.type='button';
      button.addEventListener('click',()=>complete(lesson,button));
    }
    lessons.append(card);
  }
}
async function load(){
  if(busy)return;
  busy=true;reload.disabled=true;lessons.replaceChildren();statusNode.textContent='Loading course…';
  try{render(await request(uri));}
  catch(err){statusNode.textContent='Course unavailable: '+err.message;}
  finally{busy=false;reload.disabled=false;}
}
async function complete(lesson,button){
  if(busy)return;
  busy=true;button.disabled=true;reload.disabled=true;
  try{
    const me=await request('/api/me');
    if(!me.signed_in||!me.csrf||me.user?.id!==viewerId)throw Error('Account changed; reload course');
    const data=await request('/api/scholar/v1/lessons/'+encodeURIComponent(lesson.id)+'/completion',
      {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf},
       body:JSON.stringify({content_digest:lesson.content_digest,completed:!lesson.completed})});
    render(data);
  }catch(err){
    lessons.replaceChildren();
    statusNode.textContent='Progress not updated. Refresh course: '+err.message;
  }finally{busy=false;reload.disabled=false;}
}
reload.addEventListener('click',load);
load();
