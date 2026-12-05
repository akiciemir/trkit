'use strict';

// Turkish-aware casing -- docs/spec/01-case.md.
//
// Every function is pure, NFC-normalises its input first and returns "" for "".
// Order is fixed by the spec: NFC -> Turkish table -> platform casing.

const APOSTROPHES = Object.freeze([
  "'",
  '\u2019',
  '\u02bc',
  '\u2018',
  '\u00b4',
  '`',
]);

const APOSTROPHE_SET = new Set(APOSTROPHES);
const DOT_ABOVE = '\u0307';
const DOTTED_CAPITAL_I = '\u0130';
const DOTLESS_SMALL_I = '\u0131';
const I_WITH_DOT = 'i' + DOT_ABOVE;

function checkStr(value, fn) {
  if (typeof value !== 'string') {
    const got = value === null ? 'null' : Array.isArray(value) ? 'array' : typeof value;
    throw new TypeError(`${fn}() expects string, got ${got}`);
  }
  return value;
}

function nfc(s) {
  return checkStr(s, 'nfc').normalize('NFC');
}

function nfd(s) {
  return checkStr(s, 'nfd').normalize('NFD');
}

function nfcTr(s) {
  // U+0130 is a composition exclusion, so NFC does not recompose i + U+0307.
  // Turkish text arrives decomposed often enough that trkit does it itself.
  return nfc(s).split(I_WITH_DOT).join(DOTTED_CAPITAL_I);
}

function lower(s) {
  s = checkStr(s, 'lower');
  if (!s) return '';
  const out = nfcTr(s)
    .replace(/I/g, DOTLESS_SMALL_I)
    .replace(/\u0130/g, 'i')
    .toLocaleLowerCase('tr');
  // dropping U+0307 can expose a composable pair (spec 01 section 2.7)
  return out.split(DOT_ABOVE).join('').normalize('NFC');
}

function upper(s) {
  s = checkStr(s, 'upper');
  if (!s) return '';
  // spec 01 P4 holds by construction: upper works on lower's output
  const out = lower(s)
    .replace(/i/g, DOTTED_CAPITAL_I)
    .replace(/\u0131/g, 'I')
    .toLocaleUpperCase('tr');
  return out.split(DOT_ABOVE).join('').normalize('NFC');
}

function upper1(c) {
  if (c === 'i') return DOTTED_CAPITAL_I;
  if (c === DOTLESS_SMALL_I) return 'I';
  return c.toLocaleUpperCase('tr');
}

const LETTER_RE = /\p{L}/u;
const MARK_RE = /\p{M}/u;
const DIGIT_RE = /\p{Nd}/u;

function title(s) {
  s = checkStr(s, 'title');
  if (!s) return '';

  let out = '';
  let atStart = true;
  for (const c of nfcTr(s)) {
    if (APOSTROPHE_SET.has(c)) {
      out += "'";
      atStart = false;
      continue;
    }
    if (c === DOT_ABOVE) continue;
    if (MARK_RE.test(c)) {
      out += c; // a combining mark belongs to the letter before it
      continue;
    }
    if (!LETTER_RE.test(c)) {
      out += c;
      atStart = !DIGIT_RE.test(c);
      continue;
    }
    if (atStart) {
      out += upper1(c);
      atStart = false;
    } else {
      out += c;
    }
  }
  return out.normalize('NFC');
}

module.exports = {
  APOSTROPHES,
  APOSTROPHE_SET,
  DOT_ABOVE,
  checkStr,
  lower,
  nfc,
  nfd,
  title,
  upper,
  upper1,
};
