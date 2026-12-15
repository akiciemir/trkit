'use strict';

// Turkish number readings -- docs/spec/03-suffix.md section 9.

const { stripSpace } = require('./_case.cjs');

const MAX_NUMBER = 999999999;

const ONES = [
  'sıfır',
  'bir',
  'iki',
  'üç',
  'dört',
  'beş',
  'altı',
  'yedi',
  'sekiz',
  'dokuz',
];
const TENS = [
  '',
  'on',
  'yirmi',
  'otuz',
  'kırk',
  'elli',
  'altmış',
  'yetmiş',
  'seksen',
  'doksan',
];
const NEGATIVE = 'eksi';

function toInt(n) {
  if (typeof n === 'boolean') {
    throw new TypeError('numwords() expects a number, string or float');
  }
  if (typeof n === 'number') {
    if (!Number.isFinite(n)) {
      throw new RangeError(`numwords() cannot read ${n} as a number`);
    }
    return Math.trunc(n);
  }
  if (typeof n === 'string') {
    const text = stripSpace(n);
    // the leading signs of a numeric string are ignored, as in the other ports (spec 03 section 9)
    const head = stripSpace(text.replace(/^[+-]+/, '').split(',')[0].split('.')[0]);
    const match = /^([+-]?)(\p{Nd}+)$/u.exec(head);
    if (!match) {
      throw new RangeError(`numwords() cannot read ${JSON.stringify(n)} as a number`);
    }
    return (match[1] === '-' ? -1 : 1) * Number(Array.from(match[2], digitValue).join(''));
  }
  throw new TypeError(`numwords() expects a number or string, got ${typeof n}`);
}

// Nd digits come in runs of ten, 0 to 9, so a digit's value is its distance from the run start.
function digitValue(c) {
  const cp = c.codePointAt(0);
  let zero = cp;
  while (/\p{Nd}/u.test(String.fromCodePoint(zero - 1))) zero--;
  return (cp - zero) % 10;
}

function underHundred(n) {
  const tens = Math.trunc(n / 10);
  const ones = n % 10;
  if (tens === 0) return ONES[ones];
  if (ones === 0) return TENS[tens];
  return `${TENS[tens]} ${ONES[ones]}`;
}

function underThousand(n) {
  const hundreds = Math.trunc(n / 100);
  const rest = n % 100;
  if (hundreds === 0) return underHundred(n);
  const head = hundreds === 1 ? 'yüz' : `${ONES[hundreds]} yüz`;
  return rest ? `${head} ${underHundred(rest)}` : head;
}

function underThousandScale(n) {
  const thousands = Math.trunc(n / 1000);
  const rest = n % 1000;
  if (thousands === 0) return underThousand(n);
  const head = thousands === 1 ? 'bin' : `${numwords(thousands)} bin`;
  return rest ? `${head} ${underThousand(rest)}` : head;
}

function underMillion(n) {
  const millions = Math.trunc(n / 1000000);
  const rest = n % 1000000;
  if (millions === 0) return underThousandScale(n);
  const head = `${numwords(millions)} milyon`;
  return rest ? `${head} ${underThousandScale(rest)}` : head;
}

function numwords(n) {
  const value = toInt(n);
  if (Math.abs(value) > MAX_NUMBER) {
    throw new RangeError(`numwords() supports 0..${MAX_NUMBER}, got ${value}`);
  }
  if (value < 0) return `${NEGATIVE} ${underMillion(-value)}`;
  return underMillion(value);
}

module.exports = { MAX_NUMBER, numwords };
