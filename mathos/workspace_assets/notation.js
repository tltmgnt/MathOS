"use strict";
const MathNotation = (() => {
  const MAX_LENGTH = 512, MAX_TOKENS = 256, MAX_DEPTH = 24;
  const Greek = new Set(["π", "θ", "α", "β", "γ", "λ", "μ", "σ", "φ", "ω"]);
  function tokenize(source) {
    if (typeof source !== "string" || source.length > MAX_LENGTH) throw new Error("Notation is too long.");
    const tokens = [];
    let i = 0;
    while (i < source.length) {
      const c = source[i];
      if (/\s/u.test(c)) { i++; continue; }
      const number = source.slice(i).match(/^(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)/);
      if (number) { tokens.push({kind:"number", value:number[0]}); i += number[0].length; }
      else if (source.startsWith("sqrt(", i)) { tokens.push({kind:"sqrt", value:"sqrt"}); i += 4; }
      else if (/[A-Za-z]/.test(c) || Greek.has(c)) { tokens.push({kind:"symbol", value:c}); i++; }
      else if ("+-*/^=(),;[]".includes(c) || "−×÷√".includes(c)) {
        const normalized = {"−":"-", "×":"*", "÷":"/", "√":"sqrt"}[c] || c;
        tokens.push({kind:normalized, value:normalized}); i++;
      } else throw new Error("Unsupported notation character.");
      if (tokens.length > MAX_TOKENS) throw new Error("Too many notation tokens.");
    }
    tokens.push({kind:"end"});
    return tokens;
  }

  function parse(source) {
    const tokens = tokenize(source);
    let pos = 0;
    const peek = () => tokens[pos].kind;
    function take(kind) {
      if (peek() !== kind) throw new Error("Expected " + kind + ".");
      return tokens[pos++];
    }
    const guard = depth => { if (depth > MAX_DEPTH) throw new Error("Notation is nested too deeply."); };
    function atom(depth) {
      guard(depth);
      const kind = peek();
      if (kind === "number" || kind === "symbol") {
        const t = take(kind); return {kind, value:t.value};
      }
      if (kind === "(") {
        take("("); const value = sum(depth+1); take(")"); return {kind:"group", value};
      }
      if (kind === "sqrt") {
        take("sqrt"); take("("); const value = sum(depth+1); take(")"); return {kind:"root", value};
      }
      if (kind === "[") {
        take("["); const rows = [];
        do {
          const row = [sum(depth+1)];
          while (peek() === ",") { take(","); row.push(sum(depth+1)); if (row.length > 6) throw new Error("Matrix has too many columns."); }
          rows.push(row);
          if (rows.length > 6 || row.length !== rows[0].length) throw new Error("Matrix must be rectangular and at most 6 by 6.");
          if (peek() !== ";") break;
          take(";");
        } while (true);
        take("]"); return {kind:"matrix", rows};
      }
      throw new Error("Expected a number, symbol or grouped expression.");
    }
    function power(depth) {
      guard(depth);
      const left = atom(depth);
      if (peek() === "^") { take("^"); return {kind:"power", left, right:unary(depth+1)}; }
      return left;
    }
    function unary(depth) {
      guard(depth);
      if (peek() === "+" || peek() === "-") {
        const op = take(peek()).value; return {kind:"unary", op, value:unary(depth+1)};
      }
      return power(depth);
    }
    function product(depth) {
      let left = unary(depth);
      while (["*", "/", "number", "symbol", "(", "sqrt", "["].includes(peek())) {
        if (peek() === "number" && tokens[pos-1].kind === "number") throw new Error("Separate adjacent numbers with an operator.");
        const explicit = peek() === "*" || peek() === "/";
        const op = explicit ? take(peek()).value : "*";
        // Explicit and implicit multiplication share left-associative precedence.
        left = {kind:op === "/" ? "fraction" : "binary", op, left, right:unary(depth), implicit:!explicit};
      }
      return left;
    }
    function sum(depth) {
      let left = product(depth);
      while (peek() === "+" || peek() === "-") {
        const op = take(peek()).value; left = {kind:"binary", op, left, right:product(depth)};
      }
      return left;
    }
    let result = sum(0);
    if (peek() === "=") { take("="); result = {kind:"binary", op:"=", left:result, right:sum(0)}; }
    take("end");
    return result;
  }

  // A fully parenthesized serialization preserves the parsed operation tree.
  function serialize(node) {
    switch(node.kind) {
      case "number": case "symbol": return node.value;
      case "group": return "(" + serialize(node.value) + ")";
      case "root": return "sqrt(" + serialize(node.value) + ")";
      case "unary": return node.op + "(" + serialize(node.value) + ")";
      case "power": return "(" + serialize(node.left) + ")^(" + serialize(node.right) + ")";
      case "fraction": return "(" + serialize(node.left) + ")/(" + serialize(node.right) + ")";
      case "binary":
        if (node.op === "=") return serialize(node.left) + "=" + serialize(node.right);
        return "(" + serialize(node.left) + node.op + serialize(node.right) + ")";
      case "matrix": return "[" + node.rows.map(row => row.map(serialize).join(",")).join(";") + "]";
      default: throw new Error("Unknown notation node.");
    }
  }
  function solverSupported(source) {
    if (typeof source !== "string" || !/^\s*(?:[+-]?[0-9]+\s*\*?\s*|[+-]?\s*)x\s*(?:[+-] *[0-9]+)?\s*=\s*[+-]?[0-9]+\s*$/.test(source)) return false;
    try { parse(source); return true; } catch (error) { return false; }
  }

  function render(ast, doc) {
    const ns = "http://www.w3.org/1998/Math/MathML";
    function el(tag, ...children) {
      const n = doc.createElementNS(ns, tag);
      for (const child of children) {
        if (typeof child === "string") n.appendChild(doc.createTextNode(child));
        else n.appendChild(child);
      }
      return n;
    }
    const op = s => el("mo", s);
    function node(n) {
      switch(n.kind) {
        case "number": return el("mn", n.value);
        case "symbol": return el("mi", n.value);
        case "group": return el("mrow",op("("),node(n.value),op(")"));
        case "root": return el("msqrt",node(n.value));
        case "unary": return el("mrow",op(n.op),node(n.value));
        case "fraction": return el("mfrac",node(n.left),node(n.right));
        case "power": return el("msup",node(n.left),node(n.right));
        case "binary": return el("mrow",node(n.left),op(n.op === "*" ? (n.implicit ? "\u2062" : "×") : n.op),node(n.right));
        case "matrix": return el("mrow",op("["),el("mtable",...n.rows.map(row=>el("mtr",...row.map(cell=>el("mtd",node(cell)))))),op("]"));
        default: throw new Error("Unknown notation node.");
      }
    }
    return el("math", node(ast));
  }
  return Object.freeze({parse, serialize, render, solverSupported});
})();
if (typeof module !== "undefined" && module.exports) module.exports = MathNotation;
