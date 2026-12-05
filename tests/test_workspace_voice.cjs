"use strict";
const assert=require("node:assert/strict");
const {test}=require("node:test");
const voice=require("../remetheon/workspace_assets/voice.js");
test("spoken integer equation maps to editable syntax",()=>{
 assert.equal(voice.normalize("two x plus five equals thirteen."),"2 x + 5 = 13");
 assert.equal(voice.normalize("three times x is equal to nine"),"3 * x = 9");
});
test("unknown words and ambiguous consecutive numbers stay unmodified",()=>{
 for(const text of ["square root of x","two three x equals six","one hundred x equals six"])
  assert.equal(voice.normalize(text),text);
});
test("transcript limits reject invalid input",()=>{
 for(const text of [""," ".repeat(3),"x".repeat(513),"x ".repeat(81),null])
  assert.throws(()=>voice.normalize(text));
});
test("readback includes actual verification status",()=>{
 assert.equal(voice.readback(JSON.stringify({answer:"1/3",verification_status:"verified"})),"Answer: 1/3. Verification status: verified.");
 assert.equal(voice.readback(JSON.stringify({answer:"unknown",verification_status:"unverified"})),"Answer: unknown. Verification status: unverified.");
});
test("readback rejects missing or invented status",()=>{
 for(const raw of ["No result yet.",'{"answer":"4"}','{"answer":"4","verification_status":"approved"}',"x".repeat(16385)])
  assert.throws(()=>voice.readback(raw));
});
