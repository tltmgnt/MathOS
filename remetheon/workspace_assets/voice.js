"use strict";
const WorkspaceVoice=(()=>{
 // A narrow, explicit normalization of spoken linear equations, not a general NLP solver.
 const words={zero:"0",one:"1",two:"2",three:"3",four:"4",five:"5",six:"6",seven:"7",eight:"8",nine:"9",ten:"10",eleven:"11",twelve:"12",thirteen:"13",fourteen:"14",fifteen:"15",sixteen:"16",seventeen:"17",eighteen:"18",nineteen:"19",twenty:"20",plus:"+",minus:"-",negative:"-",times:"*",equals:"=",equal:"=",ex:"x",x:"x"};
 function normalize(raw){
  if(typeof raw!=="string"||raw.length>512||!raw.trim())throw Error("Invalid transcript");
  const source=raw.trim().toLowerCase().replace(/[.!?]$/,"").replace(/\bequal to\b|\bis equal to\b/g,"equals");
  const tokens=source.match(/[a-z]+|[0-9]+|[+*=\-]|[^\s]/g)||[];
  if(tokens.length>80)throw Error("Transcript too long");
  const values=tokens.map(t=>Object.hasOwn(words,t)?words[t]:/^(?:[0-9]+|[+*=\-])$/.test(t)?t:null);
  if(values.some(t=>t===null))return raw.trim();
  // Never concatenate separate numbers: "two three" must not become 23.
  if(values.some((v,i)=>i>0&&/^\d+$/.test(v)&&/^\d+$/.test(values[i-1])))return raw.trim();
  return values.join(" ");
 }
 function readback(raw){
  if(typeof raw!=="string"||raw.length>16384)throw Error("Result outside readback bounds");
  const result=JSON.parse(raw);
  if(!result||typeof result.answer!=="string"||!["verified","unverified"].includes(result.verification_status))throw Error("No eligible result");
  return ("Answer: "+result.answer+". Verification status: "+result.verification_status+".").slice(0,1024);
 }
 function mount(win,doc){
  const by=id=>doc.getElementById(id), consent=by("voice-consent"),start=by("voice-start"),stop=by("voice-stop"),
    review=by("voice-text"),insert=by("voice-insert"),status=by("voice-status"),speak=by("voice-speak"),silence=by("voice-silence");
  const Recognition=win.SpeechRecognition||win.webkitSpeechRecognition;
  let current=null,generation=0,timer=null,speechGeneration=0,speech=null;
  function stopRecognition(){
   generation++;if(timer!==null){win.clearTimeout(timer);timer=null;}
   if(current){const r=current;current=null;try{r.abort();}catch(error){}}
   start.disabled=!Recognition||!consent.checked;stop.disabled=true;
  }
  function clear(){
   stopRecognition();review.value="";insert.disabled=true;
   consent.checked=false;start.disabled=true;cancelSpeech();status.textContent="Voice input cleared.";
  }
  function cancelSpeech(){
   speechGeneration++;speech=null;if(win.speechSynthesis)win.speechSynthesis.cancel();
  }
  consent.addEventListener("change",()=>{
   if(!consent.checked){clear();return;}
   start.disabled=!Recognition;
   status.textContent=Recognition?"Ready. Start only if you accept browser speech processing.":"Speech recognition unavailable. Type your equation instead.";
  });
  start.addEventListener("click",()=>{
   if(!Recognition||!consent.checked||current)return;
   review.value="";insert.disabled=true;
   const id=++generation;
   try{
    const r=new Recognition();current=r;r.lang="en-US";r.continuous=false;r.interimResults=false;r.maxAlternatives=1;
    r.onresult=e=>{
     if(id!==generation||!consent.checked)return;
     try{review.value=normalize(e.results[0][0].transcript);insert.disabled=!review.value.trim();
      status.textContent="Unverified transcript. Correct the equation before inserting.";
     }catch(error){status.textContent="Transcript unavailable or too long.";}
     stopRecognition();
    };
    r.onerror=()=>{if(id===generation){status.textContent="Speech recognition failed or was denied.";stopRecognition();}};
    r.onend=()=>{if(id===generation){status.textContent="Recognition ended without a transcript.";stopRecognition();}};
    r.start();start.disabled=true;stop.disabled=false;status.textContent="Listening. Stop at any time.";
    timer=win.setTimeout(()=>{if(id===generation){stopRecognition();status.textContent="Listening time limit reached.";}},15000);
   }catch(error){stopRecognition();status.textContent="Speech recognition unavailable.";}
  });
  stop.addEventListener("click",()=>{stopRecognition();status.textContent="Listening stopped.";});
  insert.addEventListener("click",()=>{
   if(!consent.checked||insert.disabled||!review.value.trim()||review.value.length>512)return;
   const input=by("problem");input.value=review.value.trim();input.dispatchEvent(new Event("input",{bubbles:true}));input.focus();
   review.value="";insert.disabled=true;status.textContent="Transcript inserted. Verify separately.";
  });
  speak.addEventListener("click",()=>{
   cancelSpeech();
   try{
    if(!win.speechSynthesis||!win.SpeechSynthesisUtterance)throw Error("Speech unavailable");
    const voice=win.speechSynthesis.getVoices().find(v=>v.localService===true&&/^en(?:-|$)/i.test(v.lang));
    if(!voice)throw Error("No local English voice");
    const utterance=new win.SpeechSynthesisUtterance(readback(by("result").textContent));
    utterance.voice=voice;utterance.lang=voice.lang;speech=utterance;const id=speechGeneration;
    utterance.onend=()=>{if(id===speechGeneration){speech=null;status.textContent="Readback finished.";}};
    utterance.onerror=()=>{if(id===speechGeneration){speech=null;status.textContent="Readback unavailable.";}};
    win.speechSynthesis.speak(utterance);status.textContent="Reading answer and verification status.";
   }catch(error){status.textContent="No local voice or eligible result. Read the displayed result instead.";}
  });
  silence.addEventListener("click",()=>{cancelSpeech();status.textContent="Readback stopped.";});
  by("problem").addEventListener("input",cancelSpeech);
  by("clear").addEventListener("click",clear);
  win.addEventListener("pagehide",clear);
  doc.addEventListener("visibilitychange",()=>{if(doc.hidden)clear();});
  start.disabled=true;stop.disabled=true;insert.disabled=true;
  if(!Recognition){consent.disabled=true;status.textContent="Browser speech recognition unavailable. Typed input remains available.";}
 }
 return Object.freeze({normalize,readback,mount});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=WorkspaceVoice;
else WorkspaceVoice.mount(window,document);
