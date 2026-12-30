'use strict';

// tokenize: split text into word, number and punctuation tokens (spec 07).

const { APOSTROPHE_SET, PY_SPACE, checkStr } = require('./_case.cjs');

const RE_CF = /\p{Cf}/u;
const RE_RUN = /[\p{L}\p{M}\p{N}\p{Cf}]/u;
const RE_LMN = /[\p{L}\p{M}\p{N}]/u;
const RE_ND = /\p{Nd}/u;
const RE_LETTER = /\p{L}/u;
const RE_WS = new RegExp(PY_SPACE, 'u');

function inRun(c) {
  return RE_RUN.test(c);
}

function tokenize(s) {
  s = checkStr(s, 'tokenize');
  const chars = Array.from(s); // iterate code points; offsets are code-point offsets
  const out = [];
  const n = chars.length;
  let i = 0;
  while (i < n) {
    const c = chars[i];
    if (RE_WS.test(c) || RE_CF.test(c)) {
      i += 1;
      continue;
    }
    if (!inRun(c)) {
      out.push([c, i, i + 1, 'punct']);
      i += 1;
      continue;
    }
    let j = i + 1;
    while (j < n) {
      const cj = chars[j];
      const nxt = j + 1 < n ? chars[j + 1] : '';
      const numberSep =
        (cj === '.' || cj === ',') && RE_ND.test(chars[j - 1]) && nxt !== '' && RE_ND.test(nxt);
      const joiner =
        APOSTROPHE_SET.has(cj) && RE_LMN.test(chars[j - 1]) && nxt !== '' && RE_LMN.test(nxt);
      if (!(inRun(cj) || numberSep || joiner)) break;
      j += 1;
    }
    while (RE_CF.test(chars[j - 1])) j -= 1;
    const text = chars.slice(i, j).join('');
    const textChars = Array.from(text);
    let head = text;
    for (let k = 0; k < textChars.length; k += 1) {
      if (APOSTROPHE_SET.has(textChars[k])) {
        head = textChars.slice(0, k).join('');
        break;
      }
    }
    let kind = 'number';
    for (const ch of head) {
      if (RE_LETTER.test(ch)) {
        kind = 'word';
        break;
      }
    }
    out.push([text, i, j, kind]);
    i = j;
  }
  return out;
}

module.exports = { tokenize };
