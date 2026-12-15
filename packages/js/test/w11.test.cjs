'use strict';

// W11: tokenize (spec 07), stem (spec 08), deasciify (spec 09).

const test = require('node:test');
const assert = require('node:assert/strict');
const trkit = require('../src/index.cjs');

// mulberry32
function prng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const SEED = 0xc0ffee;
const ALPHABET = Array.from(
  'abcçdefgğhıijklmnoöprsştuüvyz' +
    'ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ' +
    "0123456789 '’-.,_\u00ad\u200b" +
    '😀€',
);

const CF = /\p{Cf}/u;
const WS = /\p{White_Space}/u;

function seededCorpus(n = 300, maxLen = 24) {
  const rnd = prng(SEED);
  const out = ['', ' ', "İstanbul'da", '1.000,50', 'a\u00adb\u200b', '😀x'];
  for (let i = 0; i < n; i += 1) {
    const len = Math.floor(rnd() * maxLen);
    let s = '';
    for (let j = 0; j < len; j += 1) s += ALPHABET[Math.floor(rnd() * ALPHABET.length)];
    out.push(s);
  }
  return out;
}

const CORPUS = seededCorpus();

test('tokenize: unit cases (spec 07)', () => {
  assert.deepEqual(trkit.tokenize(''), []);
  assert.deepEqual(trkit.tokenize("İstanbul'da 1.000,50 TL."), [
    ["İstanbul'da", 0, 11, 'word'],
    ['1.000,50', 12, 20, 'number'],
    ['TL', 21, 23, 'word'],
    ['.', 23, 24, 'punct'],
  ]);
  assert.deepEqual(trkit.tokenize('2026\'da %50'), [
    ["2026'da", 0, 7, 'number'],
    ['%', 8, 9, 'punct'],
    ['50', 9, 11, 'number'],
  ]);
  assert.deepEqual(trkit.tokenize('H2O 5inci'), [
    ['H2O', 0, 3, 'word'],
    ['5inci', 4, 9, 'word'],
  ]);
  // format chars are invisible; offsets are code-point offsets
  assert.deepEqual(trkit.tokenize('kel\u00adime\u200b son'), [
    ['kel\u00adime', 0, 7, 'word'],
    ['son', 9, 12, 'word'],
  ]);
  assert.deepEqual(trkit.tokenize('Dr. Ayşe'), [
    ['Dr', 0, 2, 'word'],
    ['.', 2, 3, 'punct'],
    ['Ayşe', 4, 8, 'word'],
  ]);
  // code-point offsets around an astral character
  assert.deepEqual(trkit.tokenize('a😀b'), [
    ['a', 0, 1, 'word'],
    ['😀', 1, 2, 'punct'],
    ['b', 2, 3, 'word'],
  ]);
});

test('tokenize P1-P4 seeded property test (spec 07 section 6)', () => {
  for (const s of CORPUS) {
    const cps = Array.from(s);
    const tokens = trkit.tokenize(s);
    let prevEnd = 0;
    const covered = new Array(cps.length).fill(false);
    for (const [text, start, end, kind] of tokens) {
      // P1: s[start:end] == text (code-point offsets)
      assert.equal(cps.slice(start, end).join(''), text);
      // P2: tokens do not overlap and are sorted
      assert.ok(start >= prevEnd);
      prevEnd = end;
      for (let k = start; k < end; k += 1) covered[k] = true;
      // P4: punct tokens are single code points
      if (kind === 'punct') assert.equal(end - start, 1);
      else assert.ok(kind === 'word' || kind === 'number');
    }
    // P3: every character outside tokens is whitespace or a format character
    for (let k = 0; k < cps.length; k += 1) {
      if (!covered[k]) assert.ok(WS.test(cps[k]) || CF.test(cps[k]), JSON.stringify(s));
    }
  }
});

test('stem: unit cases (spec 08)', () => {
  assert.equal(trkit.stem(''), '');
  assert.equal(trkit.stem('KİTAPLARIMIZ'), 'kitap');
  assert.equal(trkit.stem('kitapları'), 'kitap');
  assert.equal(trkit.stem('ağaçlardan'), 'ağaç');
  assert.equal(trkit.stem("İstanbul'da"), 'istanbul');
  assert.equal(trkit.stem('gözlükçülerden'), 'gözlükçü');
});

test('deasciify: unit cases (spec 09)', () => {
  assert.equal(trkit.deasciify(''), '');
  assert.equal(trkit.deasciify('Opusmegi cagristiran'), 'Öpüşmeği çağrıştıran');
  assert.equal(trkit.deasciify('Turkce karakterleri duzelt'), 'Türkçe karakterleri düzelt');
  assert.equal(trkit.deasciify('Istanbul cok guzel bir sehir'), 'İstanbul çok güzel bir şehir');
  assert.equal(trkit.deasciify('zaten Türkçe yazılmış metin'), 'zaten Türkçe yazılmış metin');
  assert.equal(trkit.deasciify('1234 !?.,;'), '1234 !?.,;');
  // length (code points) is preserved
  assert.equal(Array.from(trkit.deasciify('Istanbul')).length, 8);
});

const CANDIDATES = new Set(['c', 'g', 'i', 'o', 's', 'u', 'C', 'G', 'I', 'O', 'S', 'U']);

test('deasciify never changes a non-candidate character', () => {
  for (const s of CORPUS) {
    const inCps = Array.from(s);
    const outCps = Array.from(trkit.deasciify(s));
    assert.equal(outCps.length, inCps.length, JSON.stringify(s));
    for (let k = 0; k < inCps.length; k += 1) {
      if (!CANDIDATES.has(inCps[k])) assert.equal(outCps[k], inCps[k], JSON.stringify(s));
    }
  }
});
