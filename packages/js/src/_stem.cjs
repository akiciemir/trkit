'use strict';

// stem: Snowball Turkish stemmer (spec 08), output identical to libstemmer.

const { checkStr, lower } = require('./_case.cjs');
const TurkishStemmer = require('./snowball/turkish-stemmer.cjs');

// stem(word) == snowball_turkish(lower(word)); "" -> "".
function stem(word) {
  word = checkStr(word, 'stem');
  if (!word) return '';
  // The Snowball JS runtime counts UTF-16 units and libstemmer counts code points, so each
  // astral character stands in as an unused private-use BMP character while stemming.
  const chars = Array.from(lower(word));
  const used = new Set(chars);
  const placeholder = new Map();
  const back = new Map();
  let free = 0xe000;
  const mapped = chars.map((c) => {
    if (c.length === 1) return c;
    if (!placeholder.has(c)) {
      while (used.has(String.fromCharCode(free))) free++;
      const p = String.fromCharCode(free++);
      placeholder.set(c, p);
      back.set(p, c);
    }
    return placeholder.get(c);
  });
  // A fresh stemmer per call: the generated class keeps its cursor state on the instance.
  const stemmed = new TurkishStemmer().stem(mapped.join(''));
  return back.size === 0 ? stemmed : Array.from(stemmed, (c) => back.get(c) || c).join('');
}

module.exports = { stem };
