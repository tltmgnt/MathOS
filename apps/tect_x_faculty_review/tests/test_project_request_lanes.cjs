"use strict";
// Isolated request-lane test, not a real browser or DOM integration test.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const path=require("node:path");
const source=fs.readFileSync(path.join(__dirname,"../static/projects.js"),"utf8");
const marker='el("refresh-projects").addEventListener';
assert(source.includes(marker));
const nodes=new Map();
const context=vm.createContext({AbortController,document:{getElementById(id){
 if(!nodes.has(id))nodes.set(id,{replaceChildren(){},hidden:false,disabled:false});
 return nodes.get(id);
}},assert});
vm.runInContext(source.slice(0,source.indexOf(marker))+`
const a=begin("research"), b=begin("accounts");
assert(active(a)&&active(b));
const c=begin("research");
assert(!active(a)&&active(b)&&active(c));
assert(a.signal.aborted);
invalidate();
assert(!active(b)&&!active(c)&&b.signal.aborted&&c.signal.aborted);
const d=begin("research");
assert(active(d)&&!active(c));
`,context);
console.log("Project request-lane invalidation regression passed");
