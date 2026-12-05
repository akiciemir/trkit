'use strict';

// stem: Snowball Turkish stemmer (spec 08), output identical to libstemmer.

const { checkStr, lower } = require('./_case.cjs');
const TurkishStemmer = require('./snowball/turkish-stemmer.cjs');

// stem(word) == snowball_turkish(lower(word)); "" -> "".
function stem(word) {
  word = checkStr(word, 'stem');
  if (!word) return '';
  // A fresh stemmer per call: the generated class keeps its cursor state on the instance.
  return new TurkishStemmer().stem(lower(word));
}

module.exports = { stem };
