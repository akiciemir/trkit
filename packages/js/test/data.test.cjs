'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const trkit = require('../src/index.cjs');
const embedded = require('../src/data.cjs');

const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');
const DATA = trkit.dataPath();

test('packaged data hashes match MANIFEST.json', () => {
  const manifest = trkit.dataManifest();
  assert.equal(manifest.spec, trkit.SPEC_VERSION);
  for (const entry of manifest.files) {
    const file = path.join(DATA, entry.path);
    assert.ok(fs.existsSync(file), `${entry.path} is not packaged`);
    const bytes = fs.readFileSync(file);
    assert.equal(sha256(bytes), entry.sha256, entry.path);
    assert.equal(bytes.length, entry.bytes, entry.path);
  }
});

test('VERSION records the manifest hash', () => {
  const manifest = fs.readFileSync(path.join(DATA, 'MANIFEST.json'));
  assert.equal(embedded.version.manifestSha256, sha256(manifest));
  assert.equal(embedded.version.spec, trkit.SPEC_VERSION);
});

test('embedded data.cjs is in sync with packages/js/data', () => {
  const read = (name) => JSON.parse(fs.readFileSync(path.join(DATA, name), 'utf8'));
  assert.deepEqual(embedded.exceptions, read('json/exceptions.json'));
  assert.deepEqual(embedded.abbreviations, read('json/abbreviations.json'));
  assert.deepEqual(embedded.letters, read('json/letters.json'));
  assert.deepEqual(embedded.stopwords, read('json/stopwords.tr.json'));
  assert.deepEqual(embedded.unicode, read('unicode/nfc.json'));
  assert.deepEqual(embedded.manifest, read('MANIFEST.json'));
});

test('repository data and packaged copy do not drift', (t) => {
  const repo = path.join(__dirname, '..', '..', '..', 'data');
  if (!fs.existsSync(path.join(repo, 'MANIFEST.json'))) return t.skip('not inside the monorepo');
  for (const entry of trkit.dataManifest().files) {
    const a = fs.readFileSync(path.join(repo, entry.path));
    const b = fs.readFileSync(path.join(DATA, entry.path));
    assert.ok(a.equals(b), entry.path);
  }
});

test('data accessors', () => {
  const ex = trkit.exceptions();
  assert.ok(ex.words && typeof ex.words === 'object');
  assert.ok(Object.keys(trkit.letters()).length > 0);
  assert.ok(Object.keys(trkit.abbreviations()).length > 0);
  const stop = trkit.stopwords();
  assert.ok(stop.length > 0);
  for (const w of stop) assert.equal(trkit.searchKey(w), w, w);
});

test('exceptions returns a copy', () => {
  trkit.exceptions().words.su.acc = 'changed';
  assert.equal(trkit.suffix('su', 'acc'), 'suyu');
});

test('loadExceptions returns a merged copy', () => {
  const merged = trkit.loadExceptions({ words: { zzz: { acc: 'zzzı' } } });
  assert.equal(merged.words.zzz.acc, 'zzzı');
  assert.ok(merged.words.kitap === undefined || typeof merged.words.kitap === 'object');
  assert.equal(trkit.exceptions().words.zzz, undefined);
  merged.words.ad.acc = 'changed';
  assert.notEqual(trkit.exceptions().words.ad.acc, 'changed');
});
