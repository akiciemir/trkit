'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const trkit = require('../src/index.cjs');

test('numwords string rules (N1-N3)', () => {
  for (const [input, out] of [
    ['1.000', 'bin'],
    ['1.234,5', 'bin iki yüz otuz dört'],
    ['1.5', 'bir'],
    ['1000.000', 'bin'],
    [' +7 ', 'yedi'],
    ['-5', 'eksi beş'],
    ['-0', 'sıfır'],
  ]) assert.equal(trkit.numwords(input), out, input);
  for (const bad of ['٣', '--5', '- 5', '5.', ',5', '1e3', '']) {
    assert.throws(() => trkit.numwords(bad), RangeError, bad);
  }
});

test('suffix contract (S1-S10) and prototype-key words', () => {
  for (const [word, kind, out] of [
    ['çan', 'acc', 'çanı'],
    ['şu', 'gen', 'şunun'],
    ['örgü', 'gen', 'örgünün'],
    ['örgü', 'dat', 'örgüye'],
    ['örgü', 'acc', 'örgüyü'],
    ['örgü', 'poss', 'örgüsü'],
    ['araba', 'ins', 'arabayla'],
    ['Ankara', 'eq', "Ankara'yla"],
    ['6', 'ins', "6'yla"],
    ['ev', 'ins', 'evle'],
    ['Zonguldak', 'gen', "Zonguldak'ın"],
    ['Kerkük', 'dat', "Kerkük'e"],
    ['üç', 'gen', 'üçün'],
    ['kırk', 'gen', 'kırkın'],
    ['ok', 'acc', 'oku'],
    ['çelenk', 'acc', 'çelengi'],
    ['kepenk', 'gen', 'kepengin'],
    ['40', 'gen', "40'ın"],
    ['YouTube', 'gen', "YouTube'nin"],
    ['McDonald', 'gen', "McDonald'ın"],
    ['İSTANBUL', 'gen', "İSTANBUL'un"],
    ['TÜİK', 'abl', "TÜİK'ten"],
    ['KİTAP', 'acc', "KİTAP'ı"],
    ['Ahmet', 'plur', 'Ahmetler'],
    ['Türk', 'plur', 'Türkler'],
    ['TÜİK', 'plur', "TÜİK'ler"],
    ['1980', 'plur', "1980'ler"],
    ['NATO', 'plur', "NATO'lar"],
    ['Ankara', 'dim', "Ankara'sılar"],
    ['TÜİK', 'dim', "TÜİK'iler"],
    ['6', 'nom', '6'],
    ['TBMM', 'nom', 'TBMM'],
    ['3.14', 'dat', "3.14'e"],
    ['1.000', 'dat', "1.000'e"],
    ['1.234,5', 'gen', "1.234,5'ün"],
    ['-5', 'dat', "-5'e"],
    ['٣', 'dat', '٣'],
    ['constructor', 'gen', 'constructorun'],
    ['__proto__', 'plur', '__proto__lar'],
    ['Constructor', 'dat', "Constructor'a"],
  ]) assert.equal(trkit.suffix(word, kind), out, `${word} ${kind}`);
  assert.equal(trkit.suffix('Zonguldak', 'gen', { apostrophe: false }), 'Zonguldakın');
});

test('Python whitespace in clean and tokenize', () => {
  assert.equal(trkit.clean('a\x1c\x85b\x1f'), 'a b');
  assert.equal(trkit.clean('a\x85', { collapseSpaces: false }), 'a');
  assert.deepEqual(trkit.tokenize('a\x1cb'), [['a', 0, 1, 'word'], ['b', 2, 3, 'word']]);
});

test('slug trims separators by code point', () => {
  assert.equal(trkit.slug('.a.', { sep: '😀' }), 'a');
  assert.equal(trkit.slug('a 😁', { sep: '😀', keep: '😁' }), 'a😀😁');
});
