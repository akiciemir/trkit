'use strict';

// Accessors for the normative data embedded by scripts/embed-data.cjs.
// The runtime never touches the filesystem; `dataPath()` only reports where
// the packaged copy lives for tools and tests.

const path = require('node:path');
const embedded = require('./data.cjs');

const MAX_DATA_BYTES = 2 * 1024 * 1024;
const MAX_KEYS = 100000;

function dataPath() {
  return path.join(__dirname, '..', 'data');
}

function deepCopy(value) {
  return JSON.parse(JSON.stringify(value));
}

function countKeys(doc) {
  let count = 0;
  for (const value of Object.values(doc)) {
    if (Array.isArray(value)) count += value.length;
    else if (value && typeof value === 'object') count += Object.keys(value).length;
  }
  return count;
}

function guard(name, doc, bytes) {
  if (!doc || typeof doc !== 'object') {
    throw new Error(`${name}: data is missing or malformed`);
  }
  if (bytes > MAX_DATA_BYTES) {
    throw new Error(`${name} exceeds ${MAX_DATA_BYTES} bytes (${bytes})`);
  }
  if (!Object.prototype.hasOwnProperty.call(doc, 'schema')) {
    throw new Error(`${name}: missing 'schema' field (version mismatch)`);
  }
  const count = countKeys(doc);
  if (count > MAX_KEYS) {
    throw new Error(`${name}: ${count} keys exceeds the ${MAX_KEYS} limit`);
  }
  return doc;
}

// the live table; callers outside the package get a copy from exceptions()
function exceptionTable() {
  return guard('exceptions.json', embedded.exceptions, embedded.bytes.exceptions);
}

function exceptions() {
  return deepCopy(exceptionTable());
}

function letters() {
  const doc = guard('letters.json', embedded.letters, embedded.bytes.letters);
  return { ...doc.letter };
}

function abbreviations() {
  const doc = guard('abbreviations.json', embedded.abbreviations, embedded.bytes.abbreviations);
  return { ...doc.abbr };
}

function stopwords() {
  const doc = guard('stopwords.tr.json', embedded.stopwords, embedded.bytes.stopwords);
  return [...doc.list];
}

function loadExceptions(overrides) {
  const merged = exceptions();
  if (!overrides || typeof overrides !== 'object') return merged;
  for (const [section, values] of Object.entries(overrides)) {
    const current = merged[section];
    if (
      values &&
      typeof values === 'object' &&
      !Array.isArray(values) &&
      current &&
      typeof current === 'object' &&
      !Array.isArray(current)
    ) {
      merged[section] = { ...current, ...values };
    } else {
      merged[section] = values;
    }
  }
  return merged;
}

function dataManifest() {
  return deepCopy(embedded.manifest);
}

function unicodeData() {
  return embedded.unicode;
}

module.exports = {
  abbreviations,
  dataManifest,
  dataPath,
  exceptionTable,
  exceptions,
  letters,
  loadExceptions,
  stopwords,
  unicodeData,
};
