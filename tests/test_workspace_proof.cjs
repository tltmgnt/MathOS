"use strict";
const assert=require("node:assert/strict");
const {test}=require("node:test");
const proof=require("../remetheon/workspace_assets/verify.js");
test("declared operations and exact operands parse",()=>{
 assert.deepEqual(proof.parseSteps("subtract 5: 2x=8\ndivide 2: x=4"),[
 {rule:"subtract",equation:"2x=8",operand:"5"},{rule:"divide",equation:"x=4",operand:"2"}]);
 assert.deepEqual(proof.parseSteps("divide -2/3: x=1"),[{rule:"divide",equation:"x=1",operand:"-2/3"}]);
});
test("simplify and classification have no operand",()=>{
 assert.deepEqual(proof.parseSteps("simplify: 0=0\nclassify: all"),[{rule:"simplify",equation:"0=0"},{rule:"classify",equation:"all"}]);
});
test("unknown rules, missing operands and excessive input rejected",()=>{
 for(const text of ["","divide: x=1","simplify 2: x=1","eval: x=1","x".repeat(3001),Array(13).fill("swap: x=1").join("\n")])assert.throws(()=>proof.parseSteps(text));
});
