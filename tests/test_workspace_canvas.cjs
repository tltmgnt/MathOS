"use strict";
const assert=require("node:assert/strict");
const {test}=require("node:test");
const canvas=require("../remetheon/workspace_assets/canvas.js");
test("coordinates clamp and normalize reverse selection",()=>{
 assert.deepEqual(canvas.point(-10,999),{x:0,y:540});
 assert.deepEqual(canvas.region({x:80,y:90},{x:20,y:10}),{x:20,y:10,w:60,h:80});
 assert.throws(()=>canvas.point(NaN,0));
});
test("region limits reject fractional, tiny and out-of-bounds rectangles",()=>{
 assert.ok(canvas.validRegion({x:0,y:0,w:960,h:540}));
 for(const r of [{x:0,y:0,w:7,h:8},{x:1,y:0,w:960,h:540},{x:-1,y:0,w:10,h:10},{x:0.5,y:0,w:10,h:10},null]) assert.ok(!canvas.validRegion(r));
});
test("draw undo redo and clear maintain bounded history",()=>{
 const m=canvas.model();
 assert.ok(m.begin({x:1,y:2},"#172033",4));m.add({x:20,y:30});m.finish();
 assert.equal(m.state().strokes.length,1);assert.equal(m.state().strokes[0].points.length,2);
 m.undo();assert.equal(m.state().strokes.length,0);assert.equal(m.state().redo,1);
 m.redo();assert.equal(m.state().undo,1);
 m.undo();m.begin({x:4,y:5},"#2563eb",2);m.finish();assert.equal(m.state().redo,0);
 m.clear();assert.deepEqual(m.state(),{strokes:[],undo:0,redo:0,active:false});
});
test("stroke and point limits reject unbounded drawing",()=>{
 const m=canvas.model();
 assert.equal(m.begin({x:0,y:0},"red",4),false);
 assert.equal(m.begin({x:0,y:0},"#172033",99),false);
 for(let i=0;i<100;i++){assert.ok(m.begin({x:0,y:0},"#172033",4));if(i===0)for(let j=0;j<1100;j++)m.add({x:j,y:j});m.finish();}
 assert.equal(m.state().strokes[0].points.length,1000);
 assert.equal(m.begin({x:0,y:0},"#172033",4),false);
});
test("cancel does not retain partial strokes",()=>{
 const m=canvas.model();
 m.begin({x:1,y:2},"#172033",4);m.add({x:3,y:4});
 assert.equal(m.state().active,true);m.cancel();
 assert.equal(m.state().strokes.length,0);assert.equal(m.finish(),false);
});
