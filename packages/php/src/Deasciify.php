<?php

declare(strict_types=1);

namespace TrKit;

/** Restores Turkish letters in ASCII-typed text with Deniz Yüret's decision lists (spec 09). */
final class Deasciify
{
    private const TOGGLE = [
        'c' => 'ç', 'C' => 'Ç', 'g' => 'ğ', 'G' => 'Ğ', 'i' => 'ı', 'I' => 'İ',
        'o' => 'ö', 'O' => 'Ö', 's' => 'ş', 'S' => 'Ş', 'u' => 'ü', 'U' => 'Ü',
    ];

    private const RIGHT_TURKISH = [
        'ç' => 'c', 'Ç' => 'c', 'ğ' => 'g', 'Ğ' => 'g', 'ı' => 'i', 'İ' => 'i',
        'ö' => 'o', 'Ö' => 'o', 'ş' => 's', 'Ş' => 's', 'ü' => 'u', 'Ü' => 'u',
    ];

    private const LEFT_TURKISH = [
        'ç' => 'C', 'Ç' => 'C', 'ğ' => 'G', 'Ğ' => 'G', 'ı' => 'I', 'İ' => 'i',
        'ö' => 'O', 'Ö' => 'O', 'ş' => 'S', 'Ş' => 'S', 'ü' => 'U', 'Ü' => 'U',
    ];

    public static function deasciify(string $s): string
    {
        Unicode::check($s, 'deasciify');
        $doc = Data::deasciifyTable();
        $size = (int) $doc['context_size'];
        /** @var array<string, array<string, int>> $patterns */
        $patterns = $doc['patterns'];
        $chars = Unicode::chars($s);
        foreach ($chars as $i => $c) {
            if (!isset(self::TOGGLE[$c])) {
                continue;
            }
            $m = self::matches($patterns[strtolower($c)], self::context($chars, $i, $size), $size);
            if ($m !== ($c === 'I')) {
                $chars[$i] = self::TOGGLE[$c];
            }
        }

        return implode('', $chars);
    }

    private static function right(string $c): ?string
    {
        if (strlen($c) === 1 && ctype_alpha($c)) {
            return strtolower($c);
        }

        return self::RIGHT_TURKISH[$c] ?? null;
    }

    private static function left(string $c): ?string
    {
        if (strlen($c) === 1 && ctype_alpha($c)) {
            return strtolower($c);
        }

        return self::LEFT_TURKISH[$c] ?? null;
    }

    /** @param list<string> $chars */
    private static function context(array $chars, int $point, int $size): string
    {
        $s = array_fill(0, 2 * $size + 1, ' ');
        $s[$size] = 'X';
        $i = $size + 1;
        $index = $point + 1;
        $space = false;
        $n = count($chars);
        while ($i < count($s) && !$space && $index < $n) {
            $x = self::right($chars[$index]);
            if ($x === null) {
                $i++;
                $space = true;
            } else {
                $s[$i++] = $x;
                $space = false;
            }
            $index++;
        }
        $s = array_slice($s, 0, $i);
        $i = $size - 1;
        $index = $point - 1;
        $space = false;
        while ($i >= 0 && $index >= 0) {
            $x = self::left($chars[$index]);
            if ($x === null) {
                if (!$space) {
                    $i--;
                    $space = true;
                }
            } else {
                $s[$i--] = $x;
                $space = false;
            }
            $index--;
        }

        return implode('', $s);
    }

    /** @param array<string, int> $patterns */
    private static function matches(array $patterns, string $context, int $size): bool
    {
        $rank = 2 * count($patterns);
        $len = strlen($context);
        for ($start = 0; $start <= $size; $start++) {
            for ($end = $size + 1; $end <= $len; $end++) {
                $r = $patterns[substr($context, $start, $end - $start)] ?? 0;
                if ($r !== 0 && abs($r) < abs($rank)) {
                    $rank = $r;
                }
            }
        }

        return $rank > 0;
    }
}
