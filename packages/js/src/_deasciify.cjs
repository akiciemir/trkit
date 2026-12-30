'use strict';

// deasciify: restore Turkish letters in ASCII-typed text (spec 09).
//
// Deniz Yüret's decision-list method (turkish.el, MIT). Each ASCII c/g/i/o/s/u
// is judged by the patterns that match its context; Turkish letters already in
// the input are never changed.

const { checkStr } = require('./_case.cjs');
const embedded = require('./data.cjs');

const TOGGLE = {
  c: 'ç', C: 'Ç',
  g: 'ğ', G: 'Ğ',
  i: 'ı', I: 'İ',
  o: 'ö', O: 'Ö',
  s: 'ş', S: 'Ş',
  u: 'ü', U: 'Ü',
};

function letterMap(entries) {
  const m = Object.create(null);
  for (let k = 0; k < 26; k += 1) {
    const lower = String.fromCharCode(97 + k);
    const upper = String.fromCharCode(65 + k);
    m[lower] = lower;
    m[upper] = lower;
  }
  for (const [from, to] of entries) m[from] = to;
  return m;
}

// Right context: every letter as plain lowercase ASCII.
const RIGHT = letterMap([
  ['ç', 'c'], ['Ç', 'c'],
  ['ğ', 'g'], ['Ğ', 'g'],
  ['ı', 'i'], ['İ', 'i'],
  ['ö', 'o'], ['Ö', 'o'],
  ['ş', 's'], ['Ş', 's'],
  ['ü', 'u'], ['Ü', 'u'],
]);
// Left context: Turkish letters as uppercase ASCII, the rest lowercase.
const LEFT = letterMap([
  ['ç', 'C'], ['Ç', 'C'],
  ['ğ', 'G'], ['Ğ', 'G'],
  ['ı', 'I'], ['İ', 'i'],
  ['ö', 'O'], ['Ö', 'O'],
  ['ş', 'S'], ['Ş', 'S'],
  ['ü', 'U'], ['Ü', 'U'],
]);

const table = embedded.deasciify; // {schema, context_size, patterns}
// Maps, because counting the keys of a plain object for every letter took seconds on long text
const PATTERNS = new Map(Object.entries(table.patterns).map(([c, p]) => [c, new Map(Object.entries(p))]));

function context(chars, point, size) {
  const s = new Array(2 * size + 1).fill(' ');
  s[size] = 'X';
  let i = size + 1;
  let index = point + 1;
  let space = false;
  while (i < s.length && !space && index < chars.length) {
    const x = RIGHT[chars[index]];
    if (x === undefined) {
      i += 1;
      space = true;
    } else {
      s[i] = x;
      i += 1;
      space = false;
    }
    index += 1;
  }
  s.length = i;
  i = size - 1;
  index = point - 1;
  space = false;
  while (i >= 0 && index >= 0) {
    const x = LEFT[chars[index]];
    if (x === undefined) {
      if (!space) {
        i -= 1;
        space = true;
      }
    } else {
      s[i] = x;
      i -= 1;
      space = false;
    }
    index -= 1;
  }
  return s.join('');
}

function matches(patterns, ctx, size) {
  let rank = 2 * patterns.size;
  for (let start = 0; start <= size; start += 1) {
    for (let end = size + 1; end <= ctx.length; end += 1) {
      const r = patterns.get(ctx.slice(start, end));
      if (r && Math.abs(r) < Math.abs(rank)) rank = r;
    }
  }
  return rank > 0;
}

function deasciify(s) {
  s = checkStr(s, 'deasciify');
  const size = table.context_size;
  const chars = Array.from(s); // iterate code points
  for (let i = 0; i < chars.length; i += 1) {
    const c = chars[i];
    if (!Object.prototype.hasOwnProperty.call(TOGGLE, c)) continue;
    const m = matches(PATTERNS.get(c.toLowerCase()), context(chars, i, size), size);
    if (m !== (c === 'I')) chars[i] = TOGGLE[c];
  }
  return chars.join('');
}

module.exports = { deasciify };
