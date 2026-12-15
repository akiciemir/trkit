'use strict';

// Turkish noun suffixes -- docs/spec/03-suffix.md.
//
// Noun suffixes only: plural, possessive and case. Rules first; the exception
// table in data/exceptions.json wins over every rule.

const { checkStr, lower, stripSpace, upper } = require('./_case.cjs');
const { fold } = require('./_normalize.cjs');
const { numwords } = require('./_numbers.cjs');
const { abbreviations, exceptions, letters } = require('./_data.cjs');

const SUFFIX_KINDS = Object.freeze({
  nom: Object.freeze(['nominal', 'isim']),
  gen: Object.freeze(['genitive', 'ilgi', 'genel']),
  dat: Object.freeze(['dative', 'yönelme', 'hedef']),
  abl: Object.freeze(['ablative', 'ayrilma', 'çıkma']),
  loc: Object.freeze(['locative', 'bulunma']),
  eq: Object.freeze(['equative', 'esitlik']),
  ins: Object.freeze(['instrumental', 'arac']),
  acc: Object.freeze(['accusative', 'belirtme', 'iyelik']),
  plur: Object.freeze(['plural', 'cogul', 'çoğul']),
  dim: Object.freeze([]),
});

const KIND_LOOKUP = new Map();
for (const [canonical, aliases] of Object.entries(SUFFIX_KINDS)) {
  KIND_LOOKUP.set(canonical, canonical);
  for (const alias of aliases) KIND_LOOKUP.set(alias, canonical);
}

const FRONT_VOWELS = new Set('eiöüî');
const TURKISH_VOWELS = new Set('aeıioöuüâîû');
const ASCII_VOWELS = new Set('aeiou');
const FRONT = new Set('eiöü');

const I_BY_VOWEL = {
  a: 'ı',
  e: 'i',
  ı: 'ı',
  i: 'i',
  o: 'u',
  u: 'u',
  ö: 'ü',
  ü: 'ü',
  â: 'ı',
  î: 'i',
  û: 'u',
  b: 'ı',
  c: 'i',
  d: 'ı',
  f: 'ı',
  g: 'ı',
  h: 'ı',
  k: 'ı',
  l: 'ı',
  m: 'ı',
  n: 'ı',
  p: 'ı',
  r: 'ı',
  s: 'ı',
  t: 'ı',
  v: 'ı',
  y: 'ı',
  z: 'ı',
  j: 'ı',
};

const SOFTENING = { p: 'b', ç: 'c', k: 'ğ' };
const HARD_CONSONANTS = new Set('fstkçşhp');
const NUMBER_RE = /^[+-]?\p{Nd}+(?:[.,]\p{Nd}+)*/u;
const ACRONYM_RE = /^[A-Z]{2,}$/;
// Python's str.isupper() for one character: Lu plus Other_Uppercase (Ⅷ, Ⓐ, ...).
const UPPER_RE = /\p{Uppercase}/u;

function firstChar(s) {
  for (const c of s) return c;
  return '';
}

function lastChar(s) {
  let last = '';
  for (const c of s) last = c;
  return last;
}

function canonicalKind(kind) {
  if (typeof kind !== 'string') {
    throw new TypeError(`suffix kind must be a string, got ${kind === null ? 'null' : typeof kind}`);
  }
  const canonical = KIND_LOOKUP.get(kind);
  if (!canonical) {
    throw new TypeError(
      `unknown suffix kind ${JSON.stringify(kind)}; expected one of ${Object.keys(SUFFIX_KINDS).sort().join(', ')}`,
    );
  }
  return canonical;
}

function lastVowel(word) {
  const chars = Array.from(word);
  for (let i = chars.length - 1; i >= 0; i -= 1) {
    if (TURKISH_VOWELS.has(chars[i])) return chars[i];
  }
  for (let i = chars.length - 1; i >= 0; i -= 1) {
    if (ASCII_VOWELS.has(chars[i])) return chars[i];
  }
  return null;
}

function isFront(vowel) {
  return FRONT_VOWELS.has(vowel) || FRONT.has(vowel);
}

function endsWithVowel(word) {
  if (!word) return false;
  return TURKISH_VOWELS.has(lastChar(word));
}

function soften(word) {
  const last = lastChar(word);
  if (last in SOFTENING) return word.slice(0, -1) + SOFTENING[last];
  return word;
}

function benzeyen(word) {
  const last = lastChar(word);
  return last && HARD_CONSONANTS.has(last) ? 't' : 'd';
}

function restoreCase(form, original) {
  const first = firstChar(original);
  if (first && UPPER_RE.test(first) && form) {
    const head = firstChar(form);
    return upper(head) + form.slice(head.length);
  }
  return form;
}

function wordEntry(table, word) {
  const words = table.words || {};
  if (Object.prototype.hasOwnProperty.call(words, word)) return words[word];
  return words[fold(word)];
}

function rule(base, original, kind, apostrophe, table) {
  const vowel = lastVowel(base);
  if (vowel === null) return base;

  const front = isFront(vowel);
  const a = front ? 'e' : 'a';
  const endsVowel = endsWithVowel(base);
  const absorb = front && (vowel === 'ö' || vowel === 'ü');
  const mark = apostrophe && UPPER_RE.test(firstChar(original)) ? "'" : '';

  if (kind === 'dim') {
    // spec 03 P2: acc comes from the exception table when the word has one
    const entry = wordEntry(table, base);
    const acc =
      entry && Object.prototype.hasOwnProperty.call(entry, 'acc')
        ? entry.acc
        : rule(base, original, 'acc', apostrophe, table);
    return rule(lower(acc), acc, 'plur', apostrophe, table);
  }
  if (kind === 'nom') return base;

  if (kind === 'plur') {
    const doubled = (table.double_final || {})[base];
    if (doubled) return restoreCase(doubled, original);
    return `${base}${mark}l${a}r`;
  }

  if (kind === 'eq' || kind === 'ins') return `${base}${mark}l${a}`;

  if (kind === 'abl' || kind === 'loc') {
    return `${base}${mark}${benzeyen(base)}${a}${kind === 'abl' ? 'n' : ''}`;
  }

  let buffer = '';
  if (!(absorb || !endsVowel)) {
    buffer = kind === 'gen' ? 'n' : kind === 'dat' ? 'y' : 's';
  }

  const exempt = (table.softening_exempt || {})[base] || [];
  const stem = !endsVowel && !exempt.includes(kind) ? soften(base) : base;
  const i = I_BY_VOWEL[vowel] || (front ? 'i' : 'ı');

  if (kind === 'gen') return `${stem}${mark}${buffer}${i}n`;
  if (kind === 'dat') return `${stem}${mark}${buffer}${a}`;
  return `${stem}${mark}${buffer}${i}`;
}

function numberPath(original, core, tail, kind, apostrophe, table) {
  if (tail) return original;
  const text = core.replace(/\./g, ',');
  // numwords reads digits of any script; the sign never changes the last word
  const reading = numwords(text.split(',')[0]);
  const last = reading.split(' ').pop();
  const piece = rule(last, last, kind, apostrophe, table);
  const added = piece.startsWith(last) ? piece.slice(last.length) : piece;
  let sign = '';
  let body = text;
  if (body.startsWith('+') || body.startsWith('-')) {
    sign = body[0];
    body = body.slice(1);
  }
  const mark = apostrophe ? "'" : '';
  return `${sign}${body}${mark}${added}`;
}

function readingOf(word) {
  const bare = word.replace(/[^A-Za-z]+/g, '');
  const table = abbreviations();
  let known = table[bare] || table[word];
  let override = null;
  if (known && typeof known === 'object') {
    override = known.suffix || null;
    known = known.reading;
  }
  if (known) return [String(known), override ? String(override) : null];
  if (ACRONYM_RE.test(bare)) {
    const name = letters()[bare[bare.length - 1]];
    if (name) return [name, null];
  }
  return null;
}

function acronymPath(original, reading, kind, apostrophe, table, override) {
  let added;
  if (override) {
    added = override;
  } else {
    const last = reading.split(' ').pop();
    if (!last) return original;
    const piece = rule(last, last, kind, apostrophe, table);
    added = piece.startsWith(last) ? piece.slice(last.length) : piece;
  }
  const mark = apostrophe ? "'" : '';
  return `${original}${mark}${added}`;
}

function suffix(word, kind, opts) {
  kind = canonicalKind(kind);
  word = stripSpace(checkStr(word, 'suffix'));
  if (!word) return '';

  const table = exceptions();
  word = (table.repair || {})[word] || word;
  if (!word) return '';

  const original = word;
  const base = lower(word);
  if (!base) return '';

  const apostrophe = !(opts && opts.apostrophe === false);

  const match = NUMBER_RE.exec(base);
  if (match) {
    return numberPath(
      original,
      match[0],
      word.slice(match[0].length),
      kind,
      apostrophe,
      table,
    );
  }

  const reading = readingOf(original);
  if (reading) {
    return acronymPath(original, reading[0], kind, apostrophe, table, reading[1]);
  }

  const entry = wordEntry(table, base);
  if (entry && Object.prototype.hasOwnProperty.call(entry, kind)) {
    return restoreCase(entry[kind], original);
  }

  return restoreCase(rule(base, original, kind, apostrophe, table), original);
}

module.exports = {
  SUFFIX_KINDS,
  canonicalKind,
  numwords,
  suffix,
};
