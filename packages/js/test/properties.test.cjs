'use strict';

// Fixed-seed fuzz over the P# invariants of specs 01-04 (spec 06 section 6).

const test = require('node:test');
const assert = require('node:assert/strict');
const trkit = require('../src/index.cjs');

const SEED = 0xc0ffee;
const ALPHABET = Array.from(
  'abcçdefgğhıijklmnoöprsştuüvyz' +
    'ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ' +
    "0123456789 '-.,_" +
    '​­’—İı̇',
);
const TURKISH = /[çğıöşüâîû]/u;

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

function corpus(n = 400, maxLen = 24) {
  const rnd = prng(SEED);
  const out = ['', 'I', 'İ', 'ı', 'i', 'ISPARTA', 'İSTANBUL', 'ışık'];
  for (let i = 0; i < n; i += 1) {
    const len = Math.floor(rnd() * maxLen);
    let s = '';
    for (let j = 0; j < len; j += 1) s += ALPHABET[Math.floor(rnd() * ALPHABET.length)];
    out.push(s);
  }
  return out;
}

const CORPUS = corpus();
const show = (s) => JSON.stringify(s);

function idempotent(fn) {
  for (const s of CORPUS) {
    const once = fn(s);
    assert.equal(fn(once), once, show(s));
  }
}

test('case P1 P3 P5: lower, casefold and title are idempotent', () => {
  idempotent(trkit.lower);
  idempotent(trkit.upper);
  idempotent(trkit.casefold);
  idempotent(trkit.title);
});

test('case P2: upper never leaves U+0307', () => {
  for (const s of CORPUS) assert.ok(!trkit.upper(s).includes('̇'), show(s));
});

test('case P4: upper(lower(x)) == upper(x)', () => {
  for (const s of CORPUS) assert.equal(trkit.upper(trkit.lower(s)), trkit.upper(s), show(s));
});

test('case P6 P7: ASCII outside I/i matches the platform', () => {
  const rnd = prng(SEED);
  for (let n = 0; n < 200; n += 1) {
    let s = '';
    for (let j = 0; j < 16; j += 1) {
      const c = String.fromCharCode(32 + Math.floor(rnd() * 95));
      if (c !== 'I' && c !== 'i') s += c;
    }
    assert.equal(trkit.lower(s), s.toLowerCase(), show(s));
    assert.equal(trkit.upper(s), s.toUpperCase(), show(s));
  }
  assert.equal(trkit.lower('I'), 'ı');
  assert.equal(trkit.upper('ı'), 'I');
});

test('normalize P1-P5: clean, fold, slug, fixMojibake are idempotent', () => {
  for (const s of CORPUS) {
    const once = trkit.clean(s);
    assert.equal(trkit.clean(once), once, show(s));
  }
  idempotent(trkit.fold);
  idempotent(trkit.slug);
  idempotent((s) => trkit.slug(s, { sep: '_' }));
  for (const s of CORPUS.slice(0, 150)) {
    const once = trkit.fixMojibake(s);
    assert.equal(trkit.fixMojibake(once), once, show(s));
  }
});

test('normalize P4: slug and fold carry no Turkish letters, slug is ASCII', () => {
  for (const s of CORPUS) {
    const slug = trkit.slug(s);
    assert.ok(!TURKISH.test(slug), show(s));
    assert.ok(/^[\x00-\x7f]*$/.test(slug), show(s));
    assert.ok(!TURKISH.test(trkit.fold(s)), show(s));
    assert.equal(trkit.fold(s), trkit.casefold(s), show(s));
  }
});

test('normalize P6: fixMojibake leaves clean Turkish alone', () => {
  for (const s of ['ışık', 'Çığlık Şöleni', 'İstanbul', 'ağaç']) {
    assert.equal(trkit.fixMojibake(s), s);
  }
});

test('normalize P7: clean on ASCII only collapses and trims spaces', () => {
  for (const s of CORPUS) {
    const ascii = s.replace(/[^\x20-\x7e]/g, '');
    assert.equal(trkit.clean(ascii), ascii.split(/\s+/).filter(Boolean).join(' '), show(ascii));
  }
});

const KINDS = ['nom', 'gen', 'dat', 'abl', 'loc', 'eq', 'ins', 'acc', 'poss', 'plur', 'dim'];

function words() {
  const rnd = prng(SEED);
  const cons = Array.from('bcçdfgğhjklmnprsştvyz');
  const vow = Array.from('aeıioöuü');
  const pick = (a) => a[Math.floor(rnd() * a.length)];
  const out = ['kitap', 'ağaç', 'ekmek', 'baba', 'kedi', 'ev', 'top', 'göz', 'süt', 'Ankara', 'İstanbul', 'TBMM', '45'];
  for (let i = 0; i < 300; i += 1) {
    let w = '';
    const syllables = 1 + Math.floor(rnd() * 3);
    for (let j = 0; j < syllables; j += 1) w += pick(cons) + pick(vow) + (rnd() < 0.5 ? pick(cons) : '');
    out.push(rnd() < 0.2 ? trkit.upper(w[0]) + w.slice(1) : w);
  }
  return out;
}

const WORDS = words();

test('suffix P1: nom returns the word', () => {
  for (const w of WORDS.filter((x) => /^\p{L}+$/u.test(x) && !/^[A-Z]{2,}$/.test(x))) {
    assert.equal(trkit.suffix(w, 'nom'), w, w);
  }
});

test('suffix P2: dim == plur(poss(w)) for regular nouns', () => {
  for (const w of ['kitap', 'ağaç', 'ekmek', 'baba', 'kedi', 'ev', 'top', 'göz', 'süt']) {
    assert.equal(trkit.suffix(trkit.suffix(w, 'poss'), 'plur'), trkit.suffix(w, 'dim'), w);
  }
});

test('suffix P3 P4 P8: non-empty, deterministic, fold-stable output', () => {
  for (const w of WORDS) {
    for (const k of KINDS) {
      const out = trkit.suffix(w, k);
      assert.ok(out.length > 0, `${w}|${k}`);
      assert.equal(trkit.suffix(w, k), out, `${w}|${k}`);
      const folded = trkit.fold(out);
      assert.equal(trkit.fold(folded), folded, `${w}|${k}`);
    }
  }
});

test('suffix P5: capitalised names outside the exception table take an apostrophe', () => {
  const table = trkit.exceptions().words;
  const listed = (w) => trkit.lower(w) in table;
  for (const w of WORDS.filter((x) => /^\p{Lu}\p{Ll}/u.test(x) && !listed(x))) {
    for (const k of KINDS.filter((x) => x !== 'nom' && x !== 'plur')) {
      assert.ok(trkit.suffix(w, k).includes("'"), `${w}|${k}`);
    }
    assert.ok(!trkit.suffix(w, 'plur').includes("'"), `${w}|plur`);
  }
});

test('suffix P6 P7', () => {
  assert.equal(trkit.suffix('İstanbul', 'gen'), "İstanbul'un");
  assert.throws(() => trkit.suffix('x', 'xyz'), TypeError);
});

test('search P1-P5 P7', () => {
  for (const s of CORPUS) {
    const key = trkit.searchKey(s);
    assert.equal(trkit.searchKey(key), key, show(s));
    assert.ok(!TURKISH.test(key), show(s));
    const stem = trkit.stemF5(s);
    assert.equal(trkit.stemF5(stem), stem, show(s));
    assert.ok(Array.from(stem).length <= Math.max(5, Array.from(key).length), show(s));
    for (const [display, k, st] of trkit.searchTokens(s)) {
      assert.ok(Array.from(display).length > 1, show(s));
      assert.equal(k, trkit.searchKey(display));
      assert.equal(st, trkit.stemF5(k));
    }
  }
  assert.equal(trkit.searchKey('IŞIK'), 'isik');
  assert.equal(trkit.searchKey('ışık'), 'isik');
});

test('search P6: meilisearchPreset is deterministic and returns fresh objects', () => {
  const a = trkit.meilisearchPreset();
  const b = trkit.meilisearchPreset();
  assert.deepEqual(a, b);
  a.stopWords.push('x');
  a.synonyms.tv.push('x');
  assert.deepEqual(trkit.meilisearchPreset(), b);
});

test('long input stays fast', () => {
  const start = performance.now();
  const gap = ' '.repeat(200000);
  assert.equal(trkit.clean(` a${gap}b `, { collapseSpaces: false }), `a${gap}b`);
  assert.equal(trkit.suffix(`a${gap}b`, 'dat'), `a${gap}ba`);
  assert.throws(() => trkit.numwords(`1${gap}1`), RangeError);
  assert.match(trkit.deasciify('cocuklar guzel gunes '.repeat(4000)), /^çocuklar güzel güneş /);
  assert.ok(performance.now() - start < 5000);
});
