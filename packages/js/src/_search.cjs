'use strict';

// Search helpers -- docs/spec/04-search.md.
// Index and query must use the same function.

const { APOSTROPHE_SET, checkStr, lower, nfc } = require('./_case.cjs');
const { fold } = require('./_normalize.cjs');
const { stopwords } = require('./_data.cjs');

const MEILISEARCH_SYNONYMS = { tv: ['televizyon'], telefon: ['cep', 'gsm'] };
const MEILISEARCH_TYPO_DISABLED = ['türkiye', 'istanbul'];
const TOKEN_CHAR_RE = /[\p{L}\p{N}]/u;

function searchKey(token) {
  token = checkStr(token, 'searchKey');
  if (!token) return '';
  return fold(lower(nfc(token)));
}

function stemF5(token) {
  const chars = Array.from(searchKey(token));
  return chars.length <= 5 ? chars.join('') : chars.slice(0, 5).join('');
}

function stripApostrophes(s) {
  const chars = Array.from(s);
  let start = 0;
  let end = chars.length;
  while (start < end && APOSTROPHE_SET.has(chars[start])) start += 1;
  while (end > start && APOSTROPHE_SET.has(chars[end - 1])) end -= 1;
  return chars.slice(start, end).join('');
}

function emit(tokens, current) {
  const display = stripApostrophes(current);
  if (Array.from(display).length <= 1) return;
  const key = searchKey(display);
  tokens.push([display, key, stemF5(key)]);
}

function searchTokens(text) {
  text = checkStr(text, 'searchTokens');
  if (!text) return [];
  const tokens = [];
  let current = '';
  for (const c of nfc(text)) {
    if (TOKEN_CHAR_RE.test(c) || APOSTROPHE_SET.has(c)) {
      current += c;
    } else if (current) {
      emit(tokens, current);
      current = '';
    }
  }
  if (current) emit(tokens, current);
  return tokens;
}

function meilisearchPreset() {
  return {
    stopWords: stopwords(),
    synonyms: JSON.parse(JSON.stringify(MEILISEARCH_SYNONYMS)),
    typoTolerance: {
      enabled: true,
      minWordSizeForTypos: { oneTypo: 5, twoTypos: 9 },
      disableOnWords: [...MEILISEARCH_TYPO_DISABLED],
    },
    separatorToIndex: ["'", '-'],
    prefixSearch: 'last',
  };
}

module.exports = { meilisearchPreset, searchKey, searchTokens, stemF5 };
