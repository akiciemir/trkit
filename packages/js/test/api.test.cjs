'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const trkit = require('../src/index.cjs');

test('Turkish dotted and dotless i', () => {
  assert.equal(trkit.lower('ISPARTA'), 'ısparta');
  assert.equal(trkit.lower('İSTANBUL'), 'istanbul');
  assert.equal(trkit.upper('ışık'), 'IŞIK');
  assert.equal(trkit.upper('istanbul'), 'İSTANBUL');
  assert.equal(trkit.lower('i̇'), 'i');
  assert.equal(trkit.lower('I'), 'ı');
  assert.equal(trkit.upper('ı'), 'I');
});

test('title keeps the suffix after an apostrophe lowercase', () => {
  assert.equal(trkit.title("ankara'nın kitapları"), "Ankara'nın Kitapları");
  assert.equal(trkit.title('ığdır'), 'Iğdır');
});

test('normalize family', () => {
  assert.equal(trkit.slug('Çığlık Şöleni 2026!'), 'ciglik-soleni-2026');
  assert.equal(trkit.slug('a b', { sep: '_' }), 'a_b');
  assert.equal(trkit.slug('a b c d e', { maxLen: 3 }), trkit.slug('a b c d e', { max_len: 3 }));
  assert.equal(trkit.fold('IŞIK'), 'isik');
  assert.equal(trkit.casefold('IŞIK'), 'isik');
  assert.equal(trkit.clean('  a  b​ '), 'a b');
  assert.equal(trkit.normalize('ÅŸ', { mojibake: true }), 'ş');
});

test('suffix', () => {
  assert.equal(trkit.suffix('kitap', 'acc'), 'kitabı');
  assert.equal(trkit.suffix('İstanbul', 'acc'), "İstanbul'u");
  assert.equal(trkit.suffix('Ankara', 'loc'), "Ankara'da");
  assert.equal(trkit.suffix('Ankara', 'loc', { apostrophe: false }), 'Ankarada');
  assert.equal(trkit.suffix('kitap', 'accusative'), trkit.suffix('kitap', 'acc'));
  assert.equal(trkit.canonicalKind('çoğul'), 'plur');
});

test('numwords', () => {
  assert.equal(trkit.numwords(0), 'sıfır');
  assert.equal(trkit.numwords(1001), 'bin bir');
  assert.equal(trkit.numwords(-45), 'eksi kırk beş');
  assert.equal(trkit.numwords('45,5'), 'kırk beş');
  assert.throws(() => trkit.numwords(1e9), RangeError);
});

test('search helpers', () => {
  assert.equal(trkit.searchKey('IŞIK'), 'isik');
  assert.equal(trkit.searchKey('ışık'), 'isik');
  assert.equal(trkit.stemF5('Kitaplarımız'), 'kitap');
  assert.deepEqual(trkit.searchTokens("Ankara'nın a"), [["Ankara'nın", "ankara'nin", 'ankar']]);
  const preset = trkit.meilisearchPreset();
  assert.deepEqual(preset.separatorToIndex, ["'", '-']);
  assert.deepEqual(preset.stopWords, trkit.stopwords());
});

test('empty string in, empty string out', () => {
  for (const name of ['lower', 'upper', 'title', 'casefold', 'clean', 'fold', 'slug',
    'fixMojibake', 'normalize', 'nfc', 'nfd', 'searchKey', 'stemF5']) {
    assert.equal(trkit[name](''), '', name);
  }
  assert.deepEqual(trkit.searchTokens(''), []);
  assert.equal(trkit.suffix('', 'acc'), '');
});

test('invalid input throws TypeError', () => {
  for (const name of ['lower', 'upper', 'title', 'clean', 'fold', 'slug', 'searchKey']) {
    assert.throws(() => trkit[name](null), TypeError, name);
    assert.throws(() => trkit[name](42), TypeError, name);
  }
  assert.throws(() => trkit.suffix('x', 'nope'), TypeError);
  assert.throws(() => trkit.suffix(null, 'acc'), TypeError);
});

test('versions', () => {
  assert.equal(trkit.SPEC_VERSION, '1.0.0');
  assert.match(trkit.UNICODE_VERSION, /^\d+\.\d+\.\d+$/);
});

test('ESM wrapper exposes the same functions', async () => {
  const esm = await import('../src/index.mjs');
  for (const [name, value] of Object.entries(trkit)) {
    assert.equal(esm[name], value, name);
  }
  assert.equal(esm.default, trkit);
});
