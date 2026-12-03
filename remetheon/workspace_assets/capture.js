"use strict";
(() => {
 const file=document.getElementById("capture-file"), read=document.getElementById("capture-read"),
       status=document.getElementById("capture-status"), text=document.getElementById("capture-text"),
       confirm=document.getElementById("capture-confirm"), clear=document.getElementById("capture-clear");
 let generation=0, controller=null, staged=null, fromCrop=false;
 function discard(message, resetFile=true){
  generation++;if(controller)controller.abort();controller=null;
  if(resetFile){file.value="";staged=null;fromCrop=false;}
  text.value="";text.disabled=true;confirm.disabled=true;read.disabled=false;
  status.textContent=message;
 }
 file.addEventListener("change",()=>{staged=null;fromCrop=false;discard(file.files.length?"Image selected. Choose recognize locally.":"No image selected.",false);});
 document.addEventListener("workspace-crop-ready",e=>{
  const blob=e.detail;if(!(blob instanceof Blob)||blob.type!=="image/png"||blob.size<1||blob.size>2*1024*1024)return;
  discard("Canvas region staged. Choose Recognize locally to process it.");staged=blob;fromCrop=true;read.focus();
 });
 clear.addEventListener("click",()=>discard("Image and text discarded."));
 document.getElementById("clear").addEventListener("click",()=>discard("Image and text discarded."));
 document.addEventListener("workspace-crop-discard",()=>{if(fromCrop)discard("Canvas region discarded.");});
 read.addEventListener("click",async()=>{
  const image=staged||file.files[0];
  if(!image||!["image/png","image/jpeg"].includes(image.type)||image.size<1||image.size>2*1024*1024){
   discard("Choose a PNG or JPEG of at most 2 MiB.",false);return;
  }
  discard("Recognizing locally…",false);
  const current=generation;controller=new AbortController();read.disabled=true;
  try{
   const response=await fetch("/api/ocr",{method:"POST",headers:{"Content-Type":image.type},body:image,signal:controller.signal});
   const result=await response.json();
   if(current!==generation)return;
   if(!response.ok||typeof result.text!=="string"||result.text.length>512||!result.text.trim()||result.confirmation_required!==true||result.verification_status!=="unverified")throw Error("OCR unavailable");
   file.value="";staged=null;text.value=result.text;text.disabled=false;confirm.disabled=false;
   status.textContent="Unverified recognition. Check every character before confirming.";text.focus();
  }catch(error){
   if(current===generation){status.textContent="Recognition unavailable. Check image format or install local OCR dependencies.";text.value="";text.disabled=true;confirm.disabled=true;}
  }finally{if(current===generation){controller=null;read.disabled=false;}}
 });
 confirm.addEventListener("click",()=>{
  if(confirm.disabled||!text.value.trim()||text.value.length>512)return;
  const value=text.value.trim(), input=document.getElementById("problem");
  input.value=value;input.dispatchEvent(new Event("input",{bubbles:true}));input.focus();
  discard("Text inserted. Review notation, then choose Solve and verify separately.");
 });
})();
