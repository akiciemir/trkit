<?php

declare(strict_types=1);

namespace TrKit;

use InvalidArgumentException;
use JsonException;
use RuntimeException;

/**
 * UTF-8, code point and Unicode normalisation helpers.
 *
 * PHP is used here without ext-mbstring and ext-intl: strings stay byte
 * strings, code points are handled explicitly, and NFC/NFD come from the
 * generated table in data/unicode/nfc.json (canonical decompositions, primary
 * compositions, combining classes) plus the algorithmic Hangul branch.
 *
 * @internal
 */
final class Unicode
{
    private const HANGUL_S_BASE = 0xAC00;
    private const HANGUL_S_COUNT = 11172;
    private const HANGUL_L_BASE = 0x1100;
    private const HANGUL_V_BASE = 0x1161;
    private const HANGUL_T_BASE = 0x11A7;
    private const HANGUL_L_COUNT = 19;
    private const HANGUL_V_COUNT = 21;
    private const HANGUL_T_COUNT = 28;
    private const HANGUL_N_COUNT = 588;

    /** @var array{version: string, decompose: array<int|string, array<int, int>>, compose: array<string, int>, ccc: array<int|string, int>, lower: array<int|string, int>, upper: array<int|string, int>}|null */
    private static ?array $tables = null;

    /** @return array{version: string, decompose: array<int|string, array<int, int>>, compose: array<string, int>, ccc: array<int|string, int>, lower: array<int|string, int>, upper: array<int|string, int>} */
    public static function tables(): array
    {
        if (self::$tables !== null) {
            return self::$tables;
        }
        $path = Data::dataPath() . '/unicode/nfc.json';
        $raw = @file_get_contents($path);
        if ($raw === false) {
            throw new RuntimeException("missing Unicode table: $path");
        }
        try {
            $doc = json_decode($raw, true, 512, JSON_THROW_ON_ERROR);
        } catch (JsonException $exc) {
            throw new RuntimeException("cannot read Unicode table: $path: " . $exc->getMessage(), 0, $exc);
        }
        if (!is_array($doc) || !isset($doc['decompose'], $doc['compose'], $doc['ccc'])) {
            throw new RuntimeException("malformed Unicode table: $path");
        }
        /** @var array{version: string, decompose: array<int|string, array<int, int>>, compose: array<string, int>, ccc: array<int|string, int>, lower: array<int|string, int>, upper: array<int|string, int>} $doc */
        self::$tables = $doc;

        return self::$tables;
    }

    /** Rejects byte strings that are not valid UTF-8 (the PHP analogue of a non-str input). */
    public static function check(string $s, string $fn): string
    {
        if (preg_match('//u', $s) !== 1) {
            throw new InvalidArgumentException("$fn() expects valid UTF-8");
        }

        return $s;
    }

    /** @return list<string> one entry per code point */
    public static function chars(string $s): array
    {
        if ($s === '') {
            return [];
        }
        $chars = preg_split('//u', $s, -1, PREG_SPLIT_NO_EMPTY);
        if ($chars === false) {
            throw new InvalidArgumentException('invalid UTF-8');
        }

        return $chars;
    }

    /** @return list<int> */
    public static function codePoints(string $s): array
    {
        return array_map(self::codePoint(...), self::chars($s));
    }

    /** @param list<int> $codePoints */
    public static function fromCodePoints(array $codePoints): string
    {
        $out = '';
        foreach ($codePoints as $cp) {
            $out .= self::chr($cp);
        }

        return $out;
    }

    public static function codePoint(string $ch): int
    {
        $byte = ord($ch[0]);
        if ($byte < 0x80) {
            return $byte;
        }
        if (($byte & 0xE0) === 0xC0) {
            return (($byte & 0x1F) << 6) | (ord($ch[1]) & 0x3F);
        }
        if (($byte & 0xF0) === 0xE0) {
            return (($byte & 0x0F) << 12)
                | ((ord($ch[1]) & 0x3F) << 6)
                | (ord($ch[2]) & 0x3F);
        }

        return (($byte & 0x07) << 18)
            | ((ord($ch[1]) & 0x3F) << 12)
            | ((ord($ch[2]) & 0x3F) << 6)
            | (ord($ch[3]) & 0x3F);
    }

    public static function chr(int $cp): string
    {
        if ($cp < 0x80) {
            return \chr($cp);
        }
        if ($cp < 0x800) {
            return \chr(0xC0 | ($cp >> 6)) . \chr(0x80 | ($cp & 0x3F));
        }
        if ($cp < 0x10000) {
            return \chr(0xE0 | ($cp >> 12))
                . \chr(0x80 | (($cp >> 6) & 0x3F))
                . \chr(0x80 | ($cp & 0x3F));
        }

        return \chr(0xF0 | ($cp >> 18))
            . \chr(0x80 | (($cp >> 12) & 0x3F))
            . \chr(0x80 | (($cp >> 6) & 0x3F))
            . \chr(0x80 | ($cp & 0x3F));
    }

    public static function length(string $s): int
    {
        return count(self::codePoints($s));
    }

    public static function lowerCp(int $cp): int
    {
        return self::tables()['lower'][$cp] ?? $cp;
    }

    public static function upperCp(int $cp): int
    {
        return self::tables()['upper'][$cp] ?? $cp;
    }

    public static function ccc(int $cp): int
    {
        return self::tables()['ccc'][$cp] ?? 0;
    }

    public static function nfc(string $s): string
    {
        if (self::isAscii($s)) {
            return $s;
        }
        $out = [];
        foreach (self::codePoints($s) as $cp) {
            self::decomposeCp($cp, $out);
        }
        $out = self::reorder($out);

        return self::fromCodePoints(self::compose($out));
    }

    public static function nfd(string $s): string
    {
        if (self::isAscii($s)) {
            return $s;
        }
        $out = [];
        foreach (self::codePoints($s) as $cp) {
            self::decomposeCp($cp, $out);
        }

        return self::fromCodePoints(self::reorder($out));
    }

    public static function normalizeForm(string $s, ?string $form): string
    {
        if ($form === null || $form === '') {
            return $s;
        }

        return match ($form) {
            'NFC' => self::nfc($s),
            'NFD' => self::nfd($s),
            // The packaged table holds canonical mappings only; compatibility forms would be silently wrong.
            'NFKC', 'NFKD' => throw new InvalidArgumentException("$form is not supported by the PHP port (no compatibility table)"),
            default => throw new InvalidArgumentException("unknown normalization form: $form"),
        };
    }

    /** @param list<int> $out */
    private static function decomposeCp(int $cp, array &$out): void
    {
        if ($cp >= self::HANGUL_S_BASE && $cp < self::HANGUL_S_BASE + self::HANGUL_S_COUNT) {
            $index = $cp - self::HANGUL_S_BASE;
            $out[] = self::HANGUL_L_BASE + intdiv($index, self::HANGUL_N_COUNT);
            $out[] = self::HANGUL_V_BASE + intdiv($index % self::HANGUL_N_COUNT, self::HANGUL_T_COUNT);
            $trailing = $index % self::HANGUL_T_COUNT;
            if ($trailing !== 0) {
                $out[] = self::HANGUL_T_BASE + $trailing;
            }
            return;
        }

        $parts = self::tables()['decompose'][$cp] ?? null;
        if ($parts === null) {
            $out[] = $cp;
            return;
        }
        foreach ($parts as $part) {
            self::decomposeCp($part, $out);
        }
    }

    /**
     * Canonical ordering (UAX #15): stable sort of non-starters by ccc.
     *
     * @param list<int> $codePoints
     * @return list<int>
     */
    private static function reorder(array $codePoints): array
    {
        $out = [];
        $run = []; // ccc => marks since the last starter, in input order
        $codePoints[] = 0; // a starter that flushes the last run
        foreach ($codePoints as $cp) {
            $cc = self::ccc($cp);
            if ($cc !== 0) {
                $run[$cc][] = $cp;
                continue;
            }
            if ($run !== []) {
                ksort($run);
                foreach ($run as $marks) {
                    foreach ($marks as $mark) {
                        $out[] = $mark;
                    }
                }
                $run = [];
            }
            $out[] = $cp;
        }
        array_pop($out);

        return $out;
    }

    /**
     * Canonical composition (UAX #15) including Hangul L+V and LV+T.
     *
     * @param list<int> $codePoints
     * @return list<int>
     */
    private static function compose(array $codePoints): array
    {
        if ($codePoints === []) {
            return [];
        }
        $out = [];
        $starterPos = -1;
        $lastCc = 0;
        foreach ($codePoints as $cp) {
            $cc = self::ccc($cp);
            if ($starterPos >= 0 && ($lastCc < $cc || $lastCc === 0)) {
                $composed = self::composePair($out[$starterPos], $cp);
                if ($composed !== null) {
                    $out[$starterPos] = $composed;
                    continue;
                }
            }
            if ($cc === 0) {
                $starterPos = count($out);
            }
            $lastCc = $cc;
            $out[] = $cp;
        }

        return $out;
    }

    private static function composePair(int $left, int $right): ?int
    {
        if (
            $left >= self::HANGUL_L_BASE
            && $left < self::HANGUL_L_BASE + self::HANGUL_L_COUNT
            && $right >= self::HANGUL_V_BASE
            && $right < self::HANGUL_V_BASE + self::HANGUL_V_COUNT
        ) {
            $lv = ($left - self::HANGUL_L_BASE) * self::HANGUL_V_COUNT + ($right - self::HANGUL_V_BASE);

            return self::HANGUL_S_BASE + $lv * self::HANGUL_T_COUNT;
        }
        if (
            $left >= self::HANGUL_S_BASE
            && $left < self::HANGUL_S_BASE + self::HANGUL_S_COUNT
            && ($left - self::HANGUL_S_BASE) % self::HANGUL_T_COUNT === 0
            && $right > self::HANGUL_T_BASE
            && $right < self::HANGUL_T_BASE + self::HANGUL_T_COUNT
        ) {
            return $left + ($right - self::HANGUL_T_BASE);
        }

        return self::tables()['compose'][$left . ',' . $right] ?? null;
    }

    /** Python str.isalpha() for one code point. */
    public static function isLetter(string $ch): bool
    {
        return preg_match('/^\p{L}$/u', $ch) === 1;
    }

    /** Python str.isdigit(): Nd plus the Numeric_Type=Digit code points (superscripts, circled digits). */
    public static function isDigit(string $ch): bool
    {
        return preg_match(
            '/^[\p{Nd}\x{B2}-\x{B3}\x{B9}\x{1369}-\x{1371}\x{19DA}\x{2070}\x{2074}-\x{2079}\x{2080}-\x{2089}'
            . '\x{2460}-\x{2468}\x{2474}-\x{247C}\x{2488}-\x{2490}\x{24EA}\x{24F5}-\x{24FD}\x{24FF}\x{2776}-\x{277E}'
            . '\x{2780}-\x{2788}\x{278A}-\x{2792}\x{10A40}-\x{10A43}\x{10E60}-\x{10E68}\x{11052}-\x{1105A}\x{1F100}-\x{1F10A}]$/u',
            $ch
        ) === 1;
    }

    /** Python str.isalnum() for one code point. */
    public static function isAlnum(string $ch): bool
    {
        return preg_match('/^[\p{L}\p{N}]$/u', $ch) === 1;
    }

    /** Python str.isupper() for one code point: Lu plus Other_Uppercase. */
    public static function isUpper(string $ch): bool
    {
        return preg_match('/^[\p{Lu}\x{2160}-\x{216F}\x{24B6}-\x{24CF}\x{1F130}-\x{1F149}\x{1F150}-\x{1F169}\x{1F170}-\x{1F189}]$/u', $ch) === 1;
    }

    /** Python str.isspace() set, as a regex character class. */
    public const SPACE_CLASS = '[\t\n\x0B\f\r\x1C-\x1F \x{85}\x{A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]';

    /** Python str.strip() with no argument. */
    public static function strip(string $s): string
    {
        return (string) preg_replace('/^' . self::SPACE_CLASS . '+|' . self::SPACE_CLASS . '+\z/u', '', $s);
    }

    public static function isAscii(string $s): bool
    {
        return preg_match('/^[\x00-\x7F]*$/', $s) === 1;
    }
}
