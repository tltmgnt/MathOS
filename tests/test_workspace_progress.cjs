"use strict";
const assert=require("node:assert/strict");
const {test}=require("node:test");
const {model}=require("../remetheon/workspace_assets/practice.js");
function submit(m,correct=true,assisted=false){
 const current=m.current();assert.ok(m.begin());
 if(assisted)m.hint();
 m.record({...current,correct,pattern:correct?"none":"possible-sign-error"});
}
test("three unassisted correct answers unlock the next skill",()=>{
 const m=model();submit(m);submit(m);assert.equal(m.current().skill,"isolate");
 submit(m);assert.equal(m.current().skill,"divide");assert.equal(m.state().progress[0].mastery,true);
});
test("incorrect and assisted answers interrupt a streak",()=>{
 const m=model();submit(m);submit(m,false);assert.equal(m.state().streak,0);
 submit(m);submit(m,true,true);assert.equal(m.state().streak,0);
 assert.equal(m.state().patterns["possible-sign-error"],1);
 assert.equal(m.state().correct,3);assert.equal(m.state().progress[0].unassisted,2);
});
test("all five skills complete after fifteen unassisted successes",()=>{
 const m=model();for(let i=0;i<15;i++)submit(m);
 assert.equal(m.state().complete,true);assert.equal(m.current(),null);assert.equal(m.begin(),false);
});
test("session limit and duplicate response rejection",()=>{
 const m=model();const current=m.current();m.begin();m.record({...current,correct:false,pattern:"other-incorrect"});
 assert.throws(()=>m.record({...current,correct:false,pattern:"other-incorrect"}));
 for(let i=1;i<60;i++)submit(m,false);
 assert.equal(m.state().attempts,60);assert.equal(m.state().exhausted,true);assert.equal(m.begin(),false);
});
test("fresh sessions are isolated and stale responses cannot advance",()=>{
 const m=model(),other=model();submit(m);assert.equal(other.state().attempts,0);
 m.begin();assert.throws(()=>m.record({skill:"isolate",index:0,correct:true,pattern:"none"}));
 assert.equal(m.state().attempts,1);
});
