'use strict';

// Turkish noun suffixes -- docs/spec/03-suffix.md.
//
// Noun suffixes only: plural, possessive and case. Rules first; the exception
// table in data/exceptions.json wins over every rule.

const { checkStr, lower, nfc, stripSpace, upper } = require('./_case.cjs');
const { numwords } = require('./_numbers.cjs');
const { abbreviations, exceptionTable, letters } = require('./_data.cjs');

const SUFFIX_KINDS = Object.freeze({
  nom: Object.freeze(['nominal', 'isim']),
  gen: Object.freeze(['genitive', 'ilgi', 'genel']),
  dat: Object.freeze(['dative', 'yönelme', 'hedef']),
  abl: Object.freeze(['ablative', 'ayrilma', 'çıkma']),
  loc: Object.freeze(['locative', 'bulunma']),
  eq: Object.freeze(['equative', 'esitlik']),
  ins: Object.freeze(['instrumental', 'arac']),
  acc: Object.freeze(['accusative', 'belirtme']),
  poss: Object.freeze(['possessive', 'iyelik']),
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
const NUMBER_RE = /^[+-]?[0-9]+(?:[.,][0-9]+)*/;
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

// one-syllable roots keep the consonant (üç -> üçün)
function soften(word) {
  const last = lastChar(word);
  if (!Object.hasOwn(SOFTENING, last)) return word;
  if (Array.from(word).filter((c) => TURKISH_VOWELS.has(c)).length < 2) return word;
  return word.slice(0, -1) + (word.endsWith('nk') ? 'g' : SOFTENING[last]);
}

// poss equals acc after a consonant, so the exception table keeps one form
function tableKind(kind, base) {
  return kind === 'poss' && !endsWithVowel(base) ? 'acc' : kind;
}

function benzeyen(word) {
  const last = lastChar(word);
  return last && HARD_CONSONANTS.has(last) ? 't' : 'd';
}

// an uppercase letter after the first one: McDonald, İSTANBUL
function hasInnerCaps(original) {
  const tail = Array.from(nfc(original)).slice(1).join('');
  return lower(tail) !== tail;
}

function isProper(original) {
  return UPPER_RE.test(firstChar(original));
}

function restoreCase(form, original) {
  if (hasInnerCaps(original)) {
    const source = Array.from(nfc(original));
    const base = Array.from(lower(original));
    if (source.length === base.length) {
      const out = Array.from(form);
      let kept = 0;
      while (kept < out.length && out[kept] === base[kept]) kept += 1;
      return source.slice(0, kept).join('') + out.slice(kept).join('');
    }
  }
  if (isProper(original) && form) {
    const head = firstChar(form);
    return upper(head) + form.slice(head.length);
  }
  return form;
}

// words such as "constructor" must not reach Object.prototype
function own(table, key) {
  return table && Object.hasOwn(table, key) ? table[key] : undefined;
}

// `reading`: the root is a number or acronym reading
function rule(base, original, kind, apostrophe, table, reading = false) {
  const vowel = lastVowel(base);
  if (vowel === null || kind === 'nom') return base;

  const a = isFront(vowel) ? 'e' : 'a';
  const endsVowel = endsWithVowel(base);
  const proper = isProper(original);
  const innerCaps = hasInnerCaps(original);
  const mark = apostrophe && proper ? "'" : '';

  if (kind === 'dim') {
    // spec 03 P2: poss comes from the exception table when the word has one
    const possKind = tableKind('poss', base);
    const entry = innerCaps || reading ? undefined : own(table.words, base);
    const poss = own(entry, possKind) ?? rule(base, original, possKind, apostrophe, table, reading);
    return rule(poss, original, 'plur', apostrophe, table, reading);
  }

  if (kind === 'plur') {
    const doubled = innerCaps ? undefined : own(table.double_final, base);
    if (doubled) return doubled;
    return `${base}${innerCaps && !base.includes("'") ? mark : ''}l${a}r`;
  }

  if (kind === 'eq' || kind === 'ins') return `${base}${mark}${endsVowel ? 'y' : ''}l${a}`;

  if (kind === 'abl' || kind === 'loc') {
    return `${base}${mark}${benzeyen(base)}${a}${kind === 'abl' ? 'n' : ''}`;
  }

  let buffer = '';
  if (endsVowel) {
    buffer = { gen: 'n', dat: 'y', acc: 'y', poss: 's' }[kind];
  }

  const exempt = proper || reading || (own(table.softening_exempt, base) || []).includes(kind);
  const stem = endsVowel || exempt ? base : soften(base);
  const i = I_BY_VOWEL[vowel];

  if (kind === 'gen') return `${stem}${mark}${buffer}${i}n`;
  if (kind === 'dat') return `${stem}${mark}${buffer}${a}`;
  return `${stem}${mark}${buffer}${i}`;
}

function addedEnding(reading, kind, apostrophe, table) {
  const last = reading.split(' ').pop();
  return rule(last, last, kind, apostrophe, table, true).slice(last.length);
}

function numberPath(original, core, tail, kind, apostrophe, table) {
  if (tail) return original;
  const added = addedEnding(numwords(core), kind, apostrophe, table);
  const mark = apostrophe && added ? "'" : '';
  return `${core}${mark}${added}`;
}

function readingOf(word) {
  const bare = nfc(word).replace(/\P{L}+/gu, '');
  const table = abbreviations();
  let known = own(table, bare) || own(table, word);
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
  const added = override || addedEnding(reading, kind, apostrophe, table);
  const mark = apostrophe && added ? "'" : '';
  return `${original}${mark}${added}`;
}

function suffix(word, kind, opts) {
  kind = canonicalKind(kind);
  word = stripSpace(checkStr(word, 'suffix'));
  if (!word) return '';

  const table = exceptionTable();
  word = own(table.repair, word) || word;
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

  kind = tableKind(kind, base);
  const entry = hasInnerCaps(original) ? undefined : own(table.words, base);
  if (entry && Object.hasOwn(entry, kind)) {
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
