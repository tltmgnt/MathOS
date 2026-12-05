"use strict";
const assert = require("node:assert/strict");
const {test} = require("node:test");
const notation = require("../remetheon/workspace_assets/notation.js");

function semantic(node) {
  if (node.kind === "group") return semantic(node.value);
  if (node.kind === "matrix") return ["matrix", node.rows.map(row => row.map(semantic))];
  if (node.kind === "number" || node.kind === "symbol") return [node.kind,node.value];
  if (node.kind === "root" || node.kind === "unary") return [node.kind,node.op||"",semantic(node.value)];
  return [node.kind,node.op||"",semantic(node.left),semantic(node.right)];
}
test("fraction, power, radical, matrix and Greek expressions round-trip", () => {
  for (const text of ["(x+1)/(2x)", "-x^2", "x^2^3", "sqrt(1/2)", "√(x+1)",
      "[1,2;3,4]", "[x^2,π;√(2),1/3]", "2x+5=13", "θ×2−π÷3", "1/2x"]) {
    const ast = notation.parse(text);
    assert.deepEqual(semantic(notation.parse(notation.serialize(ast))), semantic(ast), text);
  }
});
test("operation precedence is explicit", () => {
  const ast=notation.parse("-x^2+1/2");
  assert.equal(ast.op,"+");
  assert.equal(ast.left.kind,"unary");
  assert.equal(ast.left.value.kind,"power");
  assert.equal(ast.right.kind,"fraction");
  assert.equal(notation.parse("x^2^3").right.kind,"power");
  assert.equal(notation.parse("1/2x").left.kind,"fraction");
});
test("invalid, oversized and deeply nested input rejected", () => {
  for (const input of ["", "x^", "2 3", "2..3", "x=1=2", "[1,2;3]", "[1,2,3,4,5,6,7]", "sqrt()",
    "<img src=x>", "x\u0000", "(".repeat(25)+"x"+")".repeat(25), "x".repeat(513),
    "x+".repeat(129)+"x"]) assert.throws(()=>notation.parse(input), Error, input.slice(0,32));
});
test("native solve scope stays separate", () => {
  for (const input of ["2x + 5 = 13","-3x + 4 = 2","0x = 0","x = 3"])
    assert.equal(notation.solverSupported(input),true);
  for (const input of ["*x=2","x^2=4","x=1/2","sqrt(x)=2","[1,2;3,4]","θ=2","2×x=4"])
    assert.equal(notation.solverSupported(input),false);
});
test("renderer constructs only MathML nodes and text", () => {
  const doc={
    createElementNS(ns,tag){assert.equal(ns,"http://www.w3.org/1998/Math/MathML");return {tag,children:[],appendChild(c){this.children.push(c)}}},
    createTextNode(text){return {text}}
  };
  const math=notation.render(notation.parse("[x^2,1/3;sqrt(2),π]"),doc);
  const tags=[];
  function visit(n){if(n.tag){tags.push(n.tag);n.children.forEach(visit);}}
  visit(math);
  for(const name of ["math","mtable","mtr","mtd","msup","mfrac","msqrt","mi"])assert.ok(tags.includes(name));
  assert.equal(tags.filter(x=>x==="mtr").length,2);
  assert.equal(tags.filter(x=>x==="mtd").length,4);
});
