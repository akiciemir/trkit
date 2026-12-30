'use strict';

const { APOSTROPHES, lower, nfc, nfd, title, upper } = require('./_case.cjs');
const { casefold, clean, fixMojibake, fold, normalize, slug } = require('./_normalize.cjs');
const { numwords } = require('./_numbers.cjs');
const { SUFFIX_KINDS, canonicalKind, suffix } = require('./_suffix.cjs');
const { meilisearchPreset, searchKey, searchTokens, stemF5 } = require('./_search.cjs');
const { tokenize } = require('./_tokenize.cjs');
const { stem } = require('./_stem.cjs');
const { deasciify } = require('./_deasciify.cjs');
const {
  abbreviations,
  dataManifest,
  dataPath,
  exceptions,
  letters,
  loadExceptions,
  stopwords,
} = require('./_data.cjs');

const SPEC_VERSION = '1.0.0';

// Unicode version of the runtime's ICU tables, padded to x.y.z like the vectors.
const runtimeUnicode = (process.versions && process.versions.unicode) || '16.0.0';
const UNICODE_VERSION = runtimeUnicode.split('.').concat(['0', '0']).slice(0, 3).join('.');

module.exports = {
  APOSTROPHES,
  SPEC_VERSION,
  SUFFIX_KINDS,
  UNICODE_VERSION,
  abbreviations,
  canonicalKind,
  casefold,
  clean,
  dataManifest,
  dataPath,
  deasciify,
  exceptions,
  fixMojibake,
  fold,
  letters,
  loadExceptions,
  lower,
  meilisearchPreset,
  nfc,
  nfd,
  normalize,
  numwords,
  searchKey,
  searchTokens,
  slug,
  stem,
  stemF5,
  stopwords,
  suffix,
  title,
  tokenize,
  upper,
};
