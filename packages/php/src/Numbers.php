<?php

declare(strict_types=1);

namespace TrKit;

use InvalidArgumentException;

/**
 * Turkish number readings (spec 03 section 9).
 */
final class Numbers
{
    public const MAX_NUMBER = 999_999_999;

    private const ONES = ['sıfır', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz'];
    private const TENS = ['', 'on', 'yirmi', 'otuz', 'kırk', 'elli', 'altmış', 'yetmiş', 'seksen', 'doksan'];

    /**
     * numwords(45) === 'kırk beş'. Floats and decimal strings are read as their whole part;
     * dots between groups of three are thousands separators: numwords('1.000') === 'bin'.
     *
     * @throws InvalidArgumentException outside -999999999..999999999 or for unreadable strings
     */
    public static function numwords(int|string|float $n): string
    {
        $value = self::toInt($n);
        if ($value > self::MAX_NUMBER || $value < -self::MAX_NUMBER) {
            throw new InvalidArgumentException('numwords() supports 0..' . self::MAX_NUMBER . ", got $value");
        }
        if ($value < 0) {
            return 'eksi ' . self::underMillion(-$value);
        }

        return self::underMillion($value);
    }

    private static function toInt(int|string|float $n): int
    {
        if (is_int($n)) {
            return $n;
        }
        if (is_float($n)) {
            if (!is_finite($n) || abs($n) >= 1e18) {
                throw new InvalidArgumentException('numwords() supports 0..' . self::MAX_NUMBER . ", got $n");
            }

            return (int) $n;
        }
        $text = Unicode::strip(Unicode::check($n, 'numwords'));
        if (preg_match('/^[+-]?[0-9]++(?:[.,][0-9]++)*+$/D', $text) !== 1) {
            throw new InvalidArgumentException("numwords() cannot read '$n' as a number");
        }
        if (preg_match('/^[+-]?[0-9]{1,3}(?:\.[0-9]{3})++(?:,[0-9]++)?+$/D', $text) === 1) {
            $text = str_replace('.', '', $text);
        }
        $sign = $text[0] === '-' ? -1 : 1;
        $text = ltrim($text, '+-');
        $digits = ltrim(substr($text, 0, strspn($text, '0123456789')), '0');
        if (strlen($digits) > 18) {
            throw new InvalidArgumentException('numwords() supports 0..' . self::MAX_NUMBER . ", got $n");
        }

        return $sign * (int) $digits;
    }

    private static function underMillion(int $n): string
    {
        $millions = intdiv($n, 1_000_000);
        $rest = $n % 1_000_000;
        if ($millions === 0) {
            return self::underThousandScale($n);
        }
        $head = self::numwords($millions) . ' milyon';

        return $rest ? "$head " . self::underThousandScale($rest) : $head;
    }

    private static function underThousandScale(int $n): string
    {
        $thousands = intdiv($n, 1000);
        $rest = $n % 1000;
        if ($thousands === 0) {
            return self::underThousand($n);
        }
        $head = $thousands === 1 ? 'bin' : self::numwords($thousands) . ' bin';

        return $rest ? "$head " . self::underThousand($rest) : $head;
    }

    private static function underThousand(int $n): string
    {
        $hundreds = intdiv($n, 100);
        $rest = $n % 100;
        if ($hundreds === 0) {
            return self::underHundred($n);
        }
        $head = $hundreds === 1 ? 'yüz' : self::ONES[$hundreds] . ' yüz';

        return $rest ? "$head " . self::underHundred($rest) : $head;
    }

    private static function underHundred(int $n): string
    {
        $tens = intdiv($n, 10);
        $ones = $n % 10;
        if ($tens === 0) {
            return self::ONES[$ones];
        }

        return $ones === 0 ? self::TENS[$tens] : self::TENS[$tens] . ' ' . self::ONES[$ones];
    }
}
