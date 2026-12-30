'use strict';

// Cleaning, folding, slugging and mojibake repair -- docs/spec/02-normalize.md.

const { PY_SPACE, checkStr, lower, nfc, nfd, stripSpace } = require('./_case.cjs');

const ZERO_WIDTH = new Set(['\u200b', '\u200c', '\u200d', '\ufeff', '\u2060']);
const DIRECTIONS = new Set([
  '\u200e',
  '\u200f',
  '\u202a',
  '\u202b',
  '\u202c',
  '\u202d',
  '\u202e',
  '\u2066',
  '\u2067',
  '\u2068',
  '\u2069',
]);
const SOFT_HYPHEN = '\u00ad';
const PY_SPLIT_RE = new RegExp(`${PY_SPACE}+`, 'u');

const PUNCT_MAP = new Map([
  ['\u2019', "'"],
  ['\u02bc', "'"],
  ['\u2018', "'"],
  ['\u00b4', "'"],
  ['`', "'"],
  ['\u201c', '"'],
  ['\u201d', '"'],
  ['\u2013', '-'],
  ['\u2014', '-'],
  ['\u2012', '-'],
  ['\u2212', '-'],
]);

const SPACES = new Set([
  '\u00a0',
  '\u1680',
  '\u2000',
  '\u2001',
  '\u2002',
  '\u2003',
  '\u2004',
  '\u2005',
  '\u2006',
  '\u2007',
  '\u2008',
  '\u2009',
  '\u200a',
  '\u202f',
  '\u205f',
  '\u3000',
  '\t',
  '\n',
  '\r',
  '\u000b',
  '\u000c',
]);

const FOLD_MAP = new Map([
  ['\u00e7', 'c'],
  ['\u011f', 'g'],
  ['\u0131', 'i'],
  ['\u00f6', 'o'],
  ['\u015f', 's'],
  ['\u00fc', 'u'],
  ['\u00e2', 'a'],
  ['\u00ee', 'i'],
  ['\u00fb', 'u'],
  ['\u00e9', 'e'],
  ['\u00e8', 'e'],
  ['\u00f1', 'n'],
]);

function hasOwn(obj, key) {
  return Object.prototype.hasOwnProperty.call(obj, key);
}

function opt(opts, snake, camel, fallback) {
  if (opts && typeof opts === 'object') {
    if (hasOwn(opts, snake)) return opts[snake];
    if (camel && hasOwn(opts, camel)) return opts[camel];
  }
  return fallback;
}

function clean(s, opts) {
  s = checkStr(s, 'clean');
  if (!s) return '';
  const form = opt(opts, 'form', 'form', 'NFC');
  const collapseSpaces = opt(opts, 'collapse_spaces', 'collapseSpaces', true) !== false;
  const trim = opt(opts, 'trim', 'trim', true) !== false;
  const directions = opt(opts, 'directions', 'directions', false) === true;
  const keepZwnj = opt(opts, 'keep_zwnj', 'keepZwnj', false) === true;

  if (directions) {
    let kept = '';
    for (const c of s) if (!DIRECTIONS.has(c)) kept += c;
    s = kept;
  }

  let invisible = '';
  for (const c of s) {
    if (c === SOFT_HYPHEN) continue;
    if (!ZERO_WIDTH.has(c) || (keepZwnj && c === '\u200c')) invisible += c;
  }
  s = invisible;

  // The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
  if (form) s = s.normalize(form);

  let punctuation = '';
  for (const c of s) {
    punctuation += PUNCT_MAP.has(c) ? PUNCT_MAP.get(c) : c;
  }
  s = punctuation;

  let spaces = '';
  for (const c of s) spaces += SPACES.has(c) ? ' ' : c;
  s = spaces;

  if (collapseSpaces) s = s.split(PY_SPLIT_RE).filter(Boolean).join(' ');
  if (trim) s = stripSpace(s);
  return s;
}

const LATIN_MARKS = /[\u0300-\u036f]/gu;

function fold(s, opts) {
  s = checkStr(s, 'fold');
  if (!s) return '';
  const diacritics = opt(opts, 'diacritics', 'diacritics', false) === true;
  s = lower(s);
  if (diacritics) s = nfd(s).replace(LATIN_MARKS, '');
  // folding can expose a composable pair (û + U+0301, o + U+0308), so fold
  // again until nothing changes; a changing pass always composes, so it ends
  let out = foldPass(s);
  for (let again = foldPass(out); again !== out; again = foldPass(out)) out = again;
  return out;
}

function foldPass(s) {
  let out = '';
  for (const c of s) out += FOLD_MAP.has(c) ? FOLD_MAP.get(c) : c;
  return out.normalize('NFC');
}

function casefold(s, opts) {
  return fold(s, opts);
}

function stripChars(s, chars) {
  const set = new Set(chars);
  const cps = Array.from(s);
  let start = 0;
  let end = cps.length;
  while (start < end && set.has(cps[start])) start += 1;
  while (end > start && set.has(cps[end - 1])) end -= 1;
  return cps.slice(start, end).join('');
}

function slug(s, opts) {
  s = checkStr(s, 'slug');
  const sep = opt(opts, 'sep', 'sep', '-');
  const keep = opt(opts, 'keep', 'keep', '');
  const maxLen = opt(opts, 'max_len', 'maxLen', null);
  const minLen = opt(opts, 'min_len', 'minLen', 1);
  const form = opt(opts, 'form', 'form', 'NFC');
  const collapseSpaces = opt(opts, 'collapse_spaces', 'collapseSpaces', true) !== false;
  const trim = opt(opts, 'trim', 'trim', true) !== false;
  const directions = opt(opts, 'directions', 'directions', false) === true;
  const keepZwnj = opt(opts, 'keep_zwnj', 'keepZwnj', false) === true;

  s = fold(
    clean(s, {
      form,
      collapse_spaces: collapseSpaces,
      trim,
      directions,
      keep_zwnj: keepZwnj,
    }),
  );
  if (!s) return '';

  const keepSet = new Set(keep);
  const pieces = [];
  for (const c of s) {
    if (c === "'" && !keepSet.has("'")) continue;
    const isAsciiLower = c >= 'a' && c <= 'z';
    const isDigit = c >= '0' && c <= '9';
    const piece = isAsciiLower || isDigit || keepSet.has(c) ? c : sep;
    if (piece === sep && pieces.length > 0 && pieces[pieces.length - 1] === sep) continue;
    pieces.push(piece);
  }
  let result = stripChars(pieces.join(''), sep);

  if (maxLen !== null && maxLen !== undefined && Array.from(result).length > maxLen) {
    // maxLen counts code points; cut at the last separator that ends inside the limit
    const limit = Array.from(result).slice(0, maxLen).join('').length;
    const cut = sep.length > limit ? -1 : result.lastIndexOf(sep, limit - sep.length);
    result = cut > 0 ? result.slice(0, cut) : result.slice(0, limit);
    result = stripChars(result, sep);
  }

  return Array.from(result).length >= minLen ? result : '';
}

// --- mojibake repair (spec 02 section 5) -----------------------------------

const MOJI_SCORE_CHARS = new Set('ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö');
// TextDecoder is not used: Node 20 decodes windows-1252 as latin-1.
// High halves (0x80-0xFF) of the codecs Python uses; \u0000 marks a byte the codec does not define.
const MOJI_HIGH_HALVES = [
  '\u20ac\u0000\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152\u0000\u017d\u0000\u0000\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u0000\u017e\u0178' +
    '\u00a0\u00a1\u00a2\u00a3\u00a4\u00a5\u00a6\u00a7\u00a8\u00a9\u00aa\u00ab\u00ac\u00ad\u00ae\u00af\u00b0\u00b1\u00b2\u00b3\u00b4\u00b5\u00b6\u00b7\u00b8\u00b9\u00ba\u00bb\u00bc\u00bd\u00be\u00bf' +
    '\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c6\u00c7\u00c8\u00c9\u00ca\u00cb\u00cc\u00cd\u00ce\u00cf\u00d0\u00d1\u00d2\u00d3\u00d4\u00d5\u00d6\u00d7\u00d8\u00d9\u00da\u00db\u00dc\u00dd\u00de\u00df' +
    '\u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e6\u00e7\u00e8\u00e9\u00ea\u00eb\u00ec\u00ed\u00ee\u00ef\u00f0\u00f1\u00f2\u00f3\u00f4\u00f5\u00f6\u00f7\u00f8\u00f9\u00fa\u00fb\u00fc\u00fd\u00fe\u00ff',
  '\u20ac\u0000\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152\u0000\u0000\u0000\u0000\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u0000\u0000\u0178' +
    '\u00a0\u00a1\u00a2\u00a3\u00a4\u00a5\u00a6\u00a7\u00a8\u00a9\u00aa\u00ab\u00ac\u00ad\u00ae\u00af\u00b0\u00b1\u00b2\u00b3\u00b4\u00b5\u00b6\u00b7\u00b8\u00b9\u00ba\u00bb\u00bc\u00bd\u00be\u00bf' +
    '\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c6\u00c7\u00c8\u00c9\u00ca\u00cb\u00cc\u00cd\u00ce\u00cf\u011e\u00d1\u00d2\u00d3\u00d4\u00d5\u00d6\u00d7\u00d8\u00d9\u00da\u00db\u00dc\u0130\u015e\u00df' +
    '\u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e6\u00e7\u00e8\u00e9\u00ea\u00eb\u00ec\u00ed\u00ee\u00ef\u011f\u00f1\u00f2\u00f3\u00f4\u00f5\u00f6\u00f7\u00f8\u00f9\u00fa\u00fb\u00fc\u0131\u015f\u00ff',
  '\u0080\u0081\u0082\u0083\u0084\u0085\u0086\u0087\u0088\u0089\u008a\u008b\u008c\u008d\u008e\u008f\u0090\u0091\u0092\u0093\u0094\u0095\u0096\u0097\u0098\u0099\u009a\u009b\u009c\u009d\u009e\u009f' +
    '\u00a0\u00a1\u00a2\u00a3\u00a4\u00a5\u00a6\u00a7\u00a8\u00a9\u00aa\u00ab\u00ac\u00ad\u00ae\u00af\u00b0\u00b1\u00b2\u00b3\u00b4\u00b5\u00b6\u00b7\u00b8\u00b9\u00ba\u00bb\u00bc\u00bd\u00be\u00bf' +
    '\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c6\u00c7\u00c8\u00c9\u00ca\u00cb\u00cc\u00cd\u00ce\u00cf\u011e\u00d1\u00d2\u00d3\u00d4\u00d5\u00d6\u00d7\u00d8\u00d9\u00da\u00db\u00dc\u0130\u015e\u00df' +
    '\u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e6\u00e7\u00e8\u00e9\u00ea\u00eb\u00ec\u00ed\u00ee\u00ef\u011f\u00f1\u00f2\u00f3\u00f4\u00f5\u00f6\u00f7\u00f8\u00f9\u00fa\u00fb\u00fc\u0131\u015f\u00ff',
];

let encoderMaps = null;

function buildEncoderMaps() {
  return MOJI_HIGH_HALVES.map((high) => {
    const map = new Map();
    for (let byte = 0; byte < 0x80; byte += 1) map.set(String.fromCharCode(byte), byte);
    for (let i = 0; i < 0x80; i += 1) {
      if (high[i] !== '\u0000') map.set(high[i], 0x80 + i);
    }
    return map;
  });
}

function encodeLatin1(s) {
  const bytes = [];
  for (const c of s) {
    const cp = c.codePointAt(0);
    if (cp > 0xff) return null;
    bytes.push(cp);
  }
  return bytes;
}

function encodeWithMap(s, map) {
  const bytes = [];
  for (const c of s) {
    const byte = map.get(c);
    if (byte === undefined) return null;
    bytes.push(byte);
  }
  return bytes;
}

function mojiScore(s) {
  let score = 0;
  for (const c of s) {
    if (MOJI_SCORE_CHARS.has(c)) score += 1;
    else if (c >= '\u0080' && c <= '\u009f') score += 1;
  }
  return score;
}

function isDecodable(c) {
  if (c.codePointAt(0) < 0x80) return true;
  if (!encoderMaps) encoderMaps = buildEncoderMaps();
  for (const map of encoderMaps) if (map.has(c)) return true;
  return false;
}

const UTF8_DECODER = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });

function repairSegment(segment) {
  let best = segment;
  let bestScore = mojiScore(segment);
  const candidates = [encodeLatin1(segment)];
  if (!encoderMaps) encoderMaps = buildEncoderMaps();
  for (const map of encoderMaps) candidates.push(encodeWithMap(segment, map));

  for (const bytes of candidates) {
    if (bytes === null) continue;
    let candidate;
    try {
      candidate = UTF8_DECODER.decode(Uint8Array.from(bytes));
    } catch {
      continue;
    }
    const score = mojiScore(candidate);
    if (score < bestScore) {
      best = candidate;
      bestScore = score;
    }
  }
  return best;
}

function repairPass(s) {
  let out = '';
  let segment = '';
  for (const c of s) {
    if (isDecodable(c)) {
      segment += c;
      continue;
    }
    if (segment) {
      out += repairSegment(segment);
      segment = '';
    }
    out += c;
  }
  if (segment) out += repairSegment(segment);
  return out;
}

function fixMojibake(s) {
  s = checkStr(s, 'fixMojibake');
  if (!s) return '';
  // a changing pass always lowers the score, so it ends
  for (;;) {
    const candidate = repairPass(s);
    if (candidate === s) return s;
    s = candidate;
  }
}

function normalize(s, opts) {
  s = checkStr(s, 'normalize');
  if (!s) return '';
  const form = opt(opts, 'form', 'form', 'NFC');
  const mojibake = opt(opts, 'mojibake', 'mojibake', false) === true;
  const collapseSpaces = opt(opts, 'collapse_spaces', 'collapseSpaces', true) !== false;
  const trim = opt(opts, 'trim', 'trim', true) !== false;
  const doFold = opt(opts, 'fold', 'fold', false) === true;
  const stripDiacritics =
    opt(opts, 'strip_diacritics', 'stripDiacritics', false) === true;
  const directions = opt(opts, 'directions', 'directions', false) === true;
  const keepZwnj = opt(opts, 'keep_zwnj', 'keepZwnj', false) === true;

  if (mojibake) s = fixMojibake(s);
  s = clean(s, {
    form,
    collapse_spaces: collapseSpaces,
    trim,
    directions,
    keep_zwnj: keepZwnj,
  });
  if (doFold || stripDiacritics) s = fold(s, { diacritics: stripDiacritics });
  return s;
}

module.exports = {
  casefold,
  clean,
  fixMojibake,
  fold,
  normalize,
  slug,
};
