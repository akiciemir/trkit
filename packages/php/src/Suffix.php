<?php

declare(strict_types=1);

namespace TrKit;

use InvalidArgumentException;

/**
 * Turkish noun suffixes (spec 03): plural, genitive and the cases.
 * Rules first; data/exceptions.toml wins over them.
 */
final class Suffix
{
    /** spec 03 section 2: canonical kind => aliases */
    public const KINDS = [
        'nom' => ['nominal', 'isim'],
        'gen' => ['genitive', 'ilgi', 'genel'],
        'dat' => ['dative', 'yönelme', 'hedef'],
        'abl' => ['ablative', 'ayrilma', 'çıkma'],
        'loc' => ['locative', 'bulunma'],
        'eq' => ['equative', 'esitlik'],
        'ins' => ['instrumental', 'arac'],
        'acc' => ['accusative', 'belirtme'],
        'poss' => ['possessive', 'iyelik'],
        'plur' => ['plural', 'cogul', 'çoğul'],
        'dim' => [],
    ];

    // spec 03 section 4
    private const FRONT_VOWELS = ['e', 'i', 'ö', 'ü', 'î'];
    private const TURKISH_VOWELS = ['a', 'e', 'ı', 'i', 'o', 'ö', 'u', 'ü', 'â', 'î', 'û'];

    // The I of -(n)In and -I follows the last vowel with a/e raised to ı/i.
    private const I_BY_VOWEL = [
        'a' => 'ı', 'e' => 'i', 'ı' => 'ı', 'i' => 'i',
        'o' => 'u', 'u' => 'u', 'ö' => 'ü', 'ü' => 'ü',
        'â' => 'ı', 'î' => 'i', 'û' => 'u',
    ];

    // spec 03 section 6
    private const SOFTENING = ['p' => 'b', 'ç' => 'c', 'k' => 'ğ'];
    // spec 03 section 7
    private const HARD_CONSONANTS = ['f', 's', 't', 'k', 'ç', 'ş', 'h', 'p'];

    /** Canonical kind name; unknown names throw in every port. */
    public static function canonicalKind(string $kind): string
    {
        foreach (self::KINDS as $canonical => $aliases) {
            if ($kind === $canonical || in_array($kind, $aliases, true)) {
                return $canonical;
            }
        }
        $known = array_keys(self::KINDS);
        sort($known);

        throw new InvalidArgumentException("unknown suffix kind '$kind'; expected one of " . implode(', ', $known));
    }

    /** add('kitap', 'acc') === 'kitabı'; $apostrophe = false drops the apostrophe on proper nouns. */
    public static function add(string $word, string $kind, bool $apostrophe = true): string
    {
        $kind = self::canonicalKind($kind);
        $word = Unicode::strip(Unicode::check($word, 'suffix'));
        if ($word === '') {
            return '';
        }
        $table = Data::exceptions();

        // 1. repair (spec 03 section 11)
        $word = (string) ($table['repair'][$word] ?? $word);
        if ($word === '') {
            return '';
        }
        $original = $word;
        $base = Text::lower($word);
        if ($base === '') {
            return '';
        }

        // 2. numbers (spec 03 section 9)
        if (preg_match('/^[+-]?[0-9]++(?:[.,][0-9]++)*+/', $base, $m) === 1) {
            $tail = array_slice(Unicode::chars($word), Unicode::length($m[0]));

            return self::numberPath($original, $m[0], $tail !== [], $kind, $apostrophe, $table);
        }

        // 3. acronyms and abbreviations (spec 03 section 10)
        $reading = self::reading($original);
        if ($reading !== null) {
            return self::acronymPath($original, $reading[0], $kind, $apostrophe, $table, $reading[1]);
        }

        // 4. the exception table wins over every rule (spec 05 section 3.1)
        $kind = self::tableKind($kind, $base);
        $entry = self::innerCaps($original) ? null : ($table['words'][$base] ?? null);
        if (is_array($entry) && isset($entry[$kind])) {
            return self::restoreCase((string) $entry[$kind], $original);
        }

        return self::restoreCase(self::rule($base, $original, $kind, $apostrophe, $table), $original);
    }

    /** poss equals acc after a consonant, so the exception table keeps one form. */
    private static function tableKind(string $kind, string $base): string
    {
        $chars = Unicode::chars($base);

        return $kind === 'poss' && !in_array(end($chars), self::TURKISH_VOWELS, true) ? 'acc' : $kind;
    }

    /**
     * The rule engine on a lowercase root; $reading marks a number or acronym reading.
     *
     * @param array<string, mixed> $table
     */
    private static function rule(string $base, string $original, string $kind, bool $apostrophe, array $table, bool $reading = false): string
    {
        $chars = Unicode::chars($base);
        $vowel = null;
        for ($i = count($chars) - 1; $i >= 0; $i--) {
            if (in_array($chars[$i], self::TURKISH_VOWELS, true)) {
                $vowel = $chars[$i];
                break;
            }
        }
        if ($vowel === null) {
            return $base;
        }
        $front = in_array($vowel, self::FRONT_VOWELS, true);
        $a = $front ? 'e' : 'a';
        $last = $chars[count($chars) - 1];
        $endsVowel = in_array($last, self::TURKISH_VOWELS, true);
        $proper = self::startsUpper($original);
        $innerCaps = self::innerCaps($original);
        // spec 03 section 8: proper nouns take the apostrophe on every case suffix
        $mark = $apostrophe && $proper ? "'" : '';

        switch ($kind) {
            case 'dim':
                // spec 03 P2: poss comes from the exception table when the word has one
                $possKind = self::tableKind('poss', $base);
                $entry = $innerCaps || $reading ? null : ($table['words'][$base] ?? null);
                $poss = is_array($entry) && isset($entry[$possKind])
                    ? (string) $entry[$possKind]
                    : self::rule($base, $original, $possKind, $apostrophe, $table, $reading);

                return self::rule($poss, $original, 'plur', $apostrophe, $table, $reading);
            case 'nom':
                return $base;
            case 'plur':
                $doubled = $innerCaps ? '' : ($table['double_final'][$base] ?? '');
                if ($doubled !== '') {
                    return (string) $doubled;
                }
                // Türk -> Türkler, but TÜİK -> TÜİK'ler
                $keep = $innerCaps && !str_contains($base, "'") ? $mark : '';

                return "$base{$keep}l{$a}r";
            case 'eq':
            case 'ins':
                return "$base$mark" . ($endsVowel ? 'y' : '') . "l$a";
            case 'abl':
            case 'loc':
                $d = in_array($last, self::HARD_CONSONANTS, true) ? 't' : 'd';

                return "$base$mark$d$a" . ($kind === 'abl' ? 'n' : '');
        }

        // gen / dat / acc / poss: the buffer only appears after a vowel-final root (spec 03 section 5)
        $buffer = $endsVowel ? ['gen' => 'n', 'dat' => 'y', 'acc' => 'y', 'poss' => 's'][$kind] : '';
        $exempt = $proper || $reading || in_array($kind, $table['softening_exempt'][$base] ?? [], true);
        $stem = $base;
        // one-syllable roots keep the consonant: üç -> üçün
        if (!$exempt && isset(self::SOFTENING[$last]) && count(array_intersect($chars, self::TURKISH_VOWELS)) > 1) {
            $soft = $last === 'k' && ($chars[count($chars) - 2] ?? '') === 'n' ? 'g' : self::SOFTENING[$last];
            $stem = implode('', array_slice($chars, 0, -1)) . $soft;
        }
        $i = self::I_BY_VOWEL[$vowel];

        return match ($kind) {
            'gen' => "$stem$mark$buffer{$i}n",
            'dat' => "$stem$mark$buffer$a",
            default => "$stem$mark$buffer$i",
        };
    }

    /** @param array<string, mixed> $table */
    private static function numberPath(string $original, string $core, bool $hasTail, string $kind, bool $apostrophe, array $table): string
    {
        if ($hasTail) {
            return $original; // "6." keeps its punctuation, no suffix
        }
        $reading = explode(' ', Numbers::numwords($core));
        $added = self::added(end($reading), $kind, $apostrophe, $table);

        return $core . ($apostrophe && $added !== '' ? "'" : '') . $added;
    }

    /**
     * The reading whose last word drives vowel harmony, plus an optional explicit suffix.
     *
     * @return array{0: string, 1: ?string}|null
     */
    private static function reading(string $word): ?array
    {
        $bare = (string) preg_replace('/[^\p{L}]+/u', '', Unicode::nfc($word));
        $abbr = Data::abbreviations();
        $known = $abbr[$bare] ?? null;
        if ($known === null || $known === '' || $known === []) {
            $known = $abbr[$word] ?? null;
        }
        $override = null;
        if (is_array($known)) {
            $override = $known['suffix'] ?? null;
            $known = $known['reading'] ?? null;
        }
        if ($known !== null && $known !== '') {
            return [(string) $known, ($override !== null && $override !== '') ? (string) $override : null];
        }
        if (preg_match('/^[A-Z]{2,}$/D', $bare) === 1) {
            $last = Data::letters()[substr($bare, -1)] ?? '';
            if ($last !== '') {
                return [$last, null];
            }
        }

        return null;
    }

    /** @param array<string, mixed> $table */
    private static function acronymPath(string $original, string $reading, string $kind, bool $apostrophe, array $table, ?string $override): string
    {
        if ($override !== null) {
            $added = $override;
        } else {
            $parts = explode(' ', $reading);
            $last = end($parts);
            if ($last === '') {
                return $original;
            }
            $added = self::added($last, $kind, $apostrophe, $table);
        }

        return $original . ($apostrophe && $added !== '' ? "'" : '') . $added;
    }

    /**
     * The part the suffix adds to $last.
     *
     * @param array<string, mixed> $table
     */
    private static function added(string $last, string $kind, bool $apostrophe, array $table): string
    {
        $piece = self::rule($last, $last, $kind, $apostrophe, $table, true);

        return str_starts_with($piece, $last) ? substr($piece, strlen($last)) : $piece;
    }

    /** Re-apply the input's capitalisation: "Ankara" -> "Ankara'dan", "McDonald" -> "McDonald'ın". */
    private static function restoreCase(string $form, string $original): string
    {
        if (self::innerCaps($original)) {
            $source = Unicode::chars(Unicode::nfc($original));
            $base = Unicode::chars(Text::lower($original));
            if (count($source) === count($base)) {
                $chars = Unicode::chars($form);
                $kept = 0;
                while (isset($chars[$kept], $base[$kept]) && $chars[$kept] === $base[$kept]) {
                    $kept++;
                }

                return implode('', array_slice($source, 0, $kept)) . implode('', array_slice($chars, $kept));
            }
        }
        if ($form !== '' && self::startsUpper($original)) {
            $chars = Unicode::chars($form);

            return Text::upper($chars[0]) . implode('', array_slice($chars, 1));
        }

        return $form;
    }

    /** An uppercase letter after the first one: McDonald, İSTANBUL. */
    private static function innerCaps(string $original): bool
    {
        $tail = implode('', array_slice(Unicode::chars(Unicode::nfc($original)), 1));

        return Text::lower($tail) !== $tail;
    }

    private static function startsUpper(string $s): bool
    {
        return $s !== '' && Unicode::isUpper(Unicode::chars($s)[0]);
    }
}
