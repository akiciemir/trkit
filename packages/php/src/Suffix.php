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
        'acc' => ['accusative', 'belirtme', 'iyelik'],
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
        if (preg_match('/^[+-]?\p{Nd}+(?:[.,]\p{Nd}+)*/u', $base, $m) === 1) {
            $tail = array_slice(Unicode::chars($word), Unicode::length($m[0]));

            return self::numberPath($original, $m[0], $tail !== [], $kind, $apostrophe, $table);
        }

        // 3. acronyms and abbreviations (spec 03 section 10)
        $reading = self::reading($original);
        if ($reading !== null) {
            return self::acronymPath($original, $reading[0], $kind, $apostrophe, $table, $reading[1]);
        }

        // 4. the exception table wins over every rule (spec 05 section 3.1)
        $words = $table['words'] ?? [];
        $entry = $words[$base] ?? $words[Text::fold($base)] ?? null;
        if (is_array($entry) && isset($entry[$kind])) {
            return self::restoreCase((string) $entry[$kind], $original);
        }

        return self::restoreCase(self::rule($base, $original, $kind, $apostrophe, $table), $original);
    }

    /** @param array<string, mixed> $table */
    private static function rule(string $base, string $original, string $kind, bool $apostrophe, array $table): string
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
        // spec 03 section 5.1: a final ö/ü swallows the buffer
        $absorb = $vowel === 'ö' || $vowel === 'ü';
        // spec 03 section 8: proper nouns take the apostrophe on every suffix
        $mark = $apostrophe && self::startsUpper($original) ? "'" : '';

        switch ($kind) {
            case 'dim':
                // spec 03 P2: acc comes from the exception table when the word has one
                $words = $table['words'] ?? [];
                $entry = $words[$base] ?? $words[Text::fold($base)] ?? null;
                $acc = is_array($entry) && isset($entry['acc'])
                    ? (string) $entry['acc']
                    : self::rule($base, $original, 'acc', $apostrophe, $table);

                return self::rule(Text::lower($acc), $acc, 'plur', $apostrophe, $table);
            case 'nom':
                return $base;
            case 'plur':
                $doubled = $table['double_final'][$base] ?? '';
                if ($doubled !== '') {
                    return self::restoreCase((string) $doubled, $original);
                }

                return "$base{$mark}l{$a}r";
            case 'eq':
            case 'ins':
                return "$base{$mark}l$a";
            case 'abl':
            case 'loc':
                $d = in_array($last, self::HARD_CONSONANTS, true) ? 't' : 'd';

                return "$base$mark$d$a" . ($kind === 'abl' ? 'n' : '');
        }

        // gen / dat / acc: the buffer only appears after a vowel-final root (spec 03 section 5)
        $buffer = ($absorb || !$endsVowel) ? '' : ['gen' => 'n', 'dat' => 'y', 'acc' => 's'][$kind];
        $exempt = in_array($kind, $table['softening_exempt'][$base] ?? [], true);
        $stem = $base;
        if (!$endsVowel && !$exempt && isset(self::SOFTENING[$last])) {
            $stem = implode('', array_slice($chars, 0, -1)) . self::SOFTENING[$last];
        }
        $i = self::I_BY_VOWEL[$vowel];

        return match ($kind) {
            'gen' => "$stem$mark$buffer{$i}n",
            'dat' => "$stem$mark$buffer$a",
            default => "$stem$mark$buffer$i",
        };
    }

    /** Digits of any script to ASCII, as Python's int() reads them. */
    private static function asciiDigits(string $s): string
    {
        // Nd digits come in runs of ten, 0 to 9, so a digit's value is its distance from the run start.
        return (string) preg_replace_callback('/\p{Nd}/u', static function (array $m): string {
            $cp = Unicode::codePoint($m[0]);
            $zero = $cp;
            while ($zero > 0 && preg_match('/^\p{Nd}$/u', Unicode::chr($zero - 1)) === 1) {
                $zero--;
            }
            return (string) (($cp - $zero) % 10);
        }, $s);
    }

    /** @param array<string, mixed> $table */
    private static function numberPath(string $original, string $core, bool $hasTail, string $kind, bool $apostrophe, array $table): string
    {
        if ($hasTail) {
            return $original; // "6." keeps its punctuation, no suffix
        }
        $text = str_replace('.', ',', $core);
        $reading = explode(' ', Numbers::numwords((int) self::asciiDigits(explode(',', $text, 2)[0])));
        $added = self::added(end($reading), $kind, $apostrophe, $table);
        $sign = '';
        $body = $text;
        if ($body[0] === '+' || $body[0] === '-') {
            $sign = $body[0];
            $body = substr($body, 1);
        }

        return $sign . $body . ($apostrophe ? "'" : '') . $added;
    }

    /**
     * The reading whose last word drives vowel harmony, plus an optional explicit suffix.
     *
     * @return array{0: string, 1: ?string}|null
     */
    private static function reading(string $word): ?array
    {
        $bare = (string) preg_replace('/[^A-Za-z]+/', '', $word);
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

        return $original . ($apostrophe ? "'" : '') . $added;
    }

    /**
     * The part the suffix adds to $last.
     *
     * @param array<string, mixed> $table
     */
    private static function added(string $last, string $kind, bool $apostrophe, array $table): string
    {
        $piece = self::rule($last, $last, $kind, $apostrophe, $table);

        return str_starts_with($piece, $last) ? substr($piece, strlen($last)) : $piece;
    }

    /** Re-apply the input's capitalisation: "Ankara" -> "Ankara'dan". */
    private static function restoreCase(string $form, string $original): string
    {
        if ($form !== '' && self::startsUpper($original)) {
            $chars = Unicode::chars($form);

            return Text::upper($chars[0]) . implode('', array_slice($chars, 1));
        }

        return $form;
    }

    private static function startsUpper(string $s): bool
    {
        return $s !== '' && Unicode::isUpper(Unicode::chars($s)[0]);
    }
}
