/* Checks short Scheme answers on lab pages. It has its own small interpreter, so
 * the answers can be checked before lab.py is finished.
 * firehoseScheme.same(a, b): do two expressions have the same meaning, apart from
 *   spacing, the order inside + and *, and the short form of define?
 * firehoseScheme.problem(source, tests): what is wrong with a program, or "". */
window.firehoseScheme = (() => {
  "use strict";
  const fail = text => { throw Error(text); };
  const parseAll = source => {
    const tokens = source.replace(/;.*/g, "").replace(/[()]/g, " $& ").split(/\s+/).filter(Boolean);
    let at = 0;
    const one = () => {
      const token = tokens[at++];
      if (token === ")") fail("There is a ) too many.");
      if (token !== "(") return /^[-+]?(\d+\.?\d*|\.\d+)$/.test(token) ? Number(token) : token;
      const list = [];
      while (tokens[at] !== ")") {
        if (at >= tokens.length) fail("A ) is missing.");
        list.push(one());
      }
      at++;
      return list;
    };
    const all = [];
    while (at < tokens.length) all.push(one());
    return all;
  };

  /* One way to write each expression, as text. */
  const plain = tree => {
    if (!Array.isArray(tree)) return String(tree);
    if (tree[0] === "define" && Array.isArray(tree[1])) return plain(["define", tree[1][0], ["lambda", tree[1].slice(1), ...tree.slice(2)]]);
    if (tree[0] !== "+" && tree[0] !== "*") return `(${tree.map(plain).join(" ")})`;
    const parts = tree.slice(1).flatMap(part => Array.isArray(part) && part[0] === tree[0] ? part.slice(1) : [part]);
    return `(${[tree[0], ...parts.map(plain).sort()].join(" ")})`;
  };
  const same = (a, b) => {
    try { return parseAll(a).map(plain).join(" ") === parseAll(b).map(plain).join(" "); } catch { return false; }
  };

  const nil = {nil: true}, isPair = x => Array.isArray(x);
  const pair = x => isPair(x) ? x : fail("car and cdr need a cons cell.");
  const toList = items => items.reduceRight((rest, item) => [item, rest], nil);
  const items = list => {
    const found = [];
    while (list !== nil) { found.push(pair(list)[0]); list = list[1]; }
    return found;
  };
  const show = x => typeof x === "function" ? "a function" : x === true ? "#t" : x === false ? "#f" : x === nil ? "()"
    : isPair(x) ? (() => { const out = []; while (isPair(x)) { out.push(show(x[0])); x = x[1]; } return `(${out.join(" ")}${x === nil ? "" : " . " + show(x)})`; })() : String(x);
  const compare = good => (...args) => args.every((x, i) => !i || good(args[i - 1], x));
  const builtins = () => ({
    "#t": true, "#f": false, "+": (...x) => x.reduce((a, b) => a + b, 0), "*": (...x) => x.reduce((a, b) => a * b, 1),
    "-": (...x) => x.reduce((a, b) => a - b), "/": (...x) => x.reduce((a, b) => a / b),
    "equal?": compare((a, b) => a === b), "<": compare((a, b) => a < b), ">": compare((a, b) => a > b),
    "<=": compare((a, b) => a <= b), ">=": compare((a, b) => a >= b), not: x => x === false,
    cons: (a, b) => [a, b], car: x => pair(x)[0], cdr: x => pair(x)[1], list: (...x) => toList(x),
    "list?": x => { while (isPair(x)) x = x[1]; return x === nil; }, length: x => items(x).length,
    "list-ref": (x, i) => { while (i--) x = pair(x)[1]; return pair(x)[0]; },
    append: (...x) => toList(x.flatMap(items)), begin: (...x) => x.at(-1),
  });
  const run = (source, call) => {
    let steps = 0;
    const evaluate = (tree, frame) => {
      if (++steps > 300000) fail("It does not stop.");
      if (typeof tree === "number") return tree;
      if (typeof tree === "string") return tree in frame ? frame[tree] : fail(`${tree} is not defined.`);
      if (!tree.length) return nil;
      const [first, ...rest] = tree, value = x => evaluate(x, frame);
      const make = (params, body) => (...args) => {
        if (args.length !== params.length) fail("A function was called with the wrong number of arguments.");
        const inner = Object.create(frame);
        params.forEach((name, i) => { inner[name] = args[i]; });
        return evaluate(body, inner);
      };
      if (first === "define") return Array.isArray(rest[0]) ? frame[rest[0][0]] = make(rest[0].slice(1), rest[1]) : frame[rest[0]] = value(rest[1]);
      if (first === "lambda") return make(rest[0], rest[1]);
      if (first === "let") {
        const inner = Object.create(frame), values = rest[0].map(([, x]) => value(x));
        rest[0].forEach(([name], i) => { inner[name] = values[i]; });
        return evaluate(rest[1], inner);
      }
      if (first === "set!") {
        const result = value(rest[1]);
        let place = frame;
        while (place && !Object.hasOwn(place, rest[0])) place = Object.getPrototypeOf(place);
        return place ? place[rest[0]] = result : fail(`${rest[0]} is not defined.`);
      }
      if (first === "del") {
        if (!Object.hasOwn(frame, rest[0])) fail(`${rest[0]} is not defined here.`);
        const result = frame[rest[0]];
        delete frame[rest[0]];
        return result;
      }
      if (first === "if") return rest.length === 3 ? value(value(rest[0]) === true ? rest[1] : rest[2]) : fail("if needs three expressions: a test, and what to do in each case.");
      if (first === "and") return rest.every(x => value(x) !== false);
      if (first === "or") return rest.some(x => value(x) === true);
      const [f, ...args] = tree.map(value);
      return typeof f === "function" ? f(...args) : fail(`${show(f)} is not a function.`);
    };
    const frame = Object.create(Object.assign(Object.create(null), builtins()));
    let result;
    for (const tree of parseAll(source + "\n" + call)) result = evaluate(tree, frame);
    return show(result);
  };
  const problem = (source, tests) => {
    for (const [call, want] of tests) {
      const good = run("", want);
      let got;
      try { got = run(source, call); } catch (err) { return `${call} should be ${good}, but there was an error: ${err instanceof RangeError ? "It does not stop." : err.message}`; }
      if (got !== good) return `${call} should be ${good}, but it is ${got}.`;
    }
    return "";
  };
  return {same, problem};
})();
