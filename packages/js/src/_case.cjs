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

// Python's str.strip() with no argument; String.prototype.trim() also strips U+FEFF and keeps U+001C..U+001F.
const PY_SPACE = '[\t-\r\x1c- \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]';
const PY_SPACE_RE = new RegExp(PY_SPACE, 'u');

// a loop, because the regex /\s+$/ is quadratic on long inner whitespace
function stripSpace(s) {
  let start = 0;
  let end = s.length;
  while (start < end && PY_SPACE_RE.test(s[start])) start += 1;
  while (end > start && PY_SPACE_RE.test(s[end - 1])) end -= 1;
  return s.slice(start, end);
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
// Python's str.isdigit(): Nd plus the Numeric_Type=Digit code points (superscripts, circled digits, ...).
const DIGIT_RE =
  /[\p{Nd}\u{b2}-\u{b3}\u{b9}\u{1369}-\u{1371}\u{19da}\u{2070}\u{2074}-\u{2079}\u{2080}-\u{2089}\u{2460}-\u{2468}\u{2474}-\u{247c}\u{2488}-\u{2490}\u{24ea}\u{24f5}-\u{24fd}\u{24ff}\u{2776}-\u{277e}\u{2780}-\u{2788}\u{278a}-\u{2792}\u{10a40}-\u{10a43}\u{10e60}-\u{10e68}\u{11052}-\u{1105a}\u{1f100}-\u{1f10a}]/u;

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
  PY_SPACE,
  checkStr,
  lower,
  stripSpace,
  nfc,
  nfd,
  title,
  upper,
  upper1,
};
