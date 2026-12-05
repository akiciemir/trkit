<?php

declare(strict_types=1);

namespace TrKit;

/**
 * Turkish-aware casing (spec 01), normalisation (spec 02) and search keys (spec 04).
 *
 * Every function takes and returns UTF-8 strings and returns "" for "".
 * Byte strings that are not valid UTF-8 throw InvalidArgumentException.
 */
final class Text
{
    /** spec 01 section 2.6: the apostrophes title() collapses to U+0027 */
    public const APOSTROPHES = ["'", "\u{2019}", "\u{2BC}", "\u{2018}", "\u{B4}", '`'];

    private const UPPER_ASCII = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    private const LOWER_ASCII = 'abcdefghijklmnopqrstuvwxyz';
    private const DOT_ABOVE = "\u{307}";

    // spec 02 section 2.1
    private const ZERO_WIDTH = ["\u{200B}", "\u{200C}", "\u{200D}", "\u{FEFF}", "\u{2060}"];
    private const DIRECTIONS = [
        "\u{200E}", "\u{200F}", "\u{202A}", "\u{202B}", "\u{202C}", "\u{202D}", "\u{202E}",
        "\u{2066}", "\u{2067}", "\u{2068}", "\u{2069}",
    ];
    private const SOFT_HYPHEN = "\u{AD}";

    // spec 02 section 2.3
    private const PUNCT_MAP = [
        "\u{2019}" => "'", "\u{2BC}" => "'", "\u{2018}" => "'", "\u{B4}" => "'", '`' => "'",
        "\u{201C}" => '"', "\u{201D}" => '"',
        "\u{2013}" => '-', "\u{2014}" => '-', "\u{2012}" => '-', "\u{2212}" => '-',
    ];

    // spec 02 section 2.2
    private const SPACES = [
        "\u{A0}", "\u{1680}", "\u{2000}", "\u{2001}", "\u{2002}", "\u{2003}", "\u{2004}", "\u{2005}",
        "\u{2006}", "\u{2007}", "\u{2008}", "\u{2009}", "\u{200A}", "\u{202F}", "\u{205F}", "\u{3000}",
        "\t", "\n", "\r", "\x0B", "\x0C",
    ];

    // spec 02 section 3
    private const FOLD_MAP = [
        'ç' => 'c', 'ğ' => 'g', 'ı' => 'i', 'ö' => 'o', 'ş' => 's', 'ü' => 'u',
        'â' => 'a', 'î' => 'i', 'û' => 'u', 'é' => 'e', 'è' => 'e', 'ñ' => 'n',
    ];

    // spec 02 section 5: U+0080..U+009F count too
    private const MOJI_SCORE = [
        0xC2, 0xC3, 0xC4, 0xC5, 0xE0, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xE8, 0xE9, 0xEA,
        0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xF0, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5, 0xF6,
    ];
    private const MOJI_ENCODINGS = ['latin-1', 'cp1252', 'cp1254', 'iso-8859-9'];

    // Code point => byte for the windows-125x 0x80..0x9F block.
    private const CP1252_HIGH = [
        0x152 => 0x8C, 0x153 => 0x9C, 0x160 => 0x8A, 0x161 => 0x9A, 0x178 => 0x9F, 0x17D => 0x8E,
        0x17E => 0x9E, 0x192 => 0x83, 0x2C6 => 0x88, 0x2DC => 0x98, 0x2013 => 0x96, 0x2014 => 0x97,
        0x2018 => 0x91, 0x2019 => 0x92, 0x201A => 0x82, 0x201C => 0x93, 0x201D => 0x94, 0x201E => 0x84,
        0x2020 => 0x86, 0x2021 => 0x87, 0x2022 => 0x95, 0x2026 => 0x85, 0x2030 => 0x89, 0x2039 => 0x8B,
        0x203A => 0x9B, 0x20AC => 0x80, 0x2122 => 0x99,
    ];
    // Turkish letters that cp1254 and ISO-8859-9 put where Latin-1 has Ð Ý Þ ð ý þ.
    private const TURKISH_BYTES = [0x11E => 0xD0, 0x11F => 0xF0, 0x130 => 0xDD, 0x131 => 0xFD, 0x15E => 0xDE, 0x15F => 0xFE];

    private const CASE_IGNORABLE = '/^[\p{Mn}\p{Me}\p{Cf}\p{Lm}\p{Sk}\'.:\x{B7}\x{387}\x{55F}\x{5F4}\x{2018}\x{2019}'
        . '\x{2024}\x{2027}\x{FE13}\x{FE52}\x{FE55}\x{FF07}\x{FF0E}\x{FF1A}]$/u';
    private const CASED = '/^[\p{Ll}\p{Lu}\p{Lt}\x{AA}\x{BA}\x{2B0}-\x{2B8}\x{2C0}-\x{2C1}\x{2E0}-\x{2E4}\x{345}\x{37A}'
        . '\x{10FC}\x{1D2C}-\x{1D6A}\x{1D78}\x{1D9B}-\x{1DBF}\x{2071}\x{207F}\x{2090}-\x{209C}\x{2160}-\x{217F}'
        . '\x{24B6}-\x{24E9}\x{2C7C}-\x{2C7D}\x{A69C}-\x{A69D}\x{A770}\x{A7F2}-\x{A7F4}\x{A7F8}-\x{A7F9}\x{AB5C}-\x{AB5F}'
        . '\x{AB69}\x{10780}\x{10783}-\x{10785}\x{10787}-\x{107B0}\x{107B2}-\x{107BA}\x{1E030}-\x{1E06D}'
        . '\x{1F130}-\x{1F149}\x{1F150}-\x{1F169}\x{1F170}-\x{1F189}]$/u';

    // Python str.upper() mappings that expand to more than one code point (SpecialCasing.txt).
    private const SPECIAL_UPPER = [
        0xDF => "\u{53}\u{53}", 0x149 => "\u{2BC}\u{4E}", 0x1F0 => "\u{4A}\u{30C}", 0x390 => "\u{399}\u{308}\u{301}",
        0x3B0 => "\u{3A5}\u{308}\u{301}", 0x587 => "\u{535}\u{552}", 0x1E96 => "\u{48}\u{331}", 0x1E97 => "\u{54}\u{308}",
        0x1E98 => "\u{57}\u{30A}", 0x1E99 => "\u{59}\u{30A}", 0x1E9A => "\u{41}\u{2BE}", 0x1F50 => "\u{3A5}\u{313}",
        0x1F52 => "\u{3A5}\u{313}\u{300}", 0x1F54 => "\u{3A5}\u{313}\u{301}", 0x1F56 => "\u{3A5}\u{313}\u{342}", 0x1F80 => "\u{1F08}\u{399}",
        0x1F81 => "\u{1F09}\u{399}", 0x1F82 => "\u{1F0A}\u{399}", 0x1F83 => "\u{1F0B}\u{399}", 0x1F84 => "\u{1F0C}\u{399}",
        0x1F85 => "\u{1F0D}\u{399}", 0x1F86 => "\u{1F0E}\u{399}", 0x1F87 => "\u{1F0F}\u{399}", 0x1F88 => "\u{1F08}\u{399}",
        0x1F89 => "\u{1F09}\u{399}", 0x1F8A => "\u{1F0A}\u{399}", 0x1F8B => "\u{1F0B}\u{399}", 0x1F8C => "\u{1F0C}\u{399}",
        0x1F8D => "\u{1F0D}\u{399}", 0x1F8E => "\u{1F0E}\u{399}", 0x1F8F => "\u{1F0F}\u{399}", 0x1F90 => "\u{1F28}\u{399}",
        0x1F91 => "\u{1F29}\u{399}", 0x1F92 => "\u{1F2A}\u{399}", 0x1F93 => "\u{1F2B}\u{399}", 0x1F94 => "\u{1F2C}\u{399}",
        0x1F95 => "\u{1F2D}\u{399}", 0x1F96 => "\u{1F2E}\u{399}", 0x1F97 => "\u{1F2F}\u{399}", 0x1F98 => "\u{1F28}\u{399}",
        0x1F99 => "\u{1F29}\u{399}", 0x1F9A => "\u{1F2A}\u{399}", 0x1F9B => "\u{1F2B}\u{399}", 0x1F9C => "\u{1F2C}\u{399}",
        0x1F9D => "\u{1F2D}\u{399}", 0x1F9E => "\u{1F2E}\u{399}", 0x1F9F => "\u{1F2F}\u{399}", 0x1FA0 => "\u{1F68}\u{399}",
        0x1FA1 => "\u{1F69}\u{399}", 0x1FA2 => "\u{1F6A}\u{399}", 0x1FA3 => "\u{1F6B}\u{399}", 0x1FA4 => "\u{1F6C}\u{399}",
        0x1FA5 => "\u{1F6D}\u{399}", 0x1FA6 => "\u{1F6E}\u{399}", 0x1FA7 => "\u{1F6F}\u{399}", 0x1FA8 => "\u{1F68}\u{399}",
        0x1FA9 => "\u{1F69}\u{399}", 0x1FAA => "\u{1F6A}\u{399}", 0x1FAB => "\u{1F6B}\u{399}", 0x1FAC => "\u{1F6C}\u{399}",
        0x1FAD => "\u{1F6D}\u{399}", 0x1FAE => "\u{1F6E}\u{399}", 0x1FAF => "\u{1F6F}\u{399}", 0x1FB2 => "\u{1FBA}\u{399}",
        0x1FB3 => "\u{391}\u{399}", 0x1FB4 => "\u{386}\u{399}", 0x1FB6 => "\u{391}\u{342}", 0x1FB7 => "\u{391}\u{342}\u{399}",
        0x1FBC => "\u{391}\u{399}", 0x1FC2 => "\u{1FCA}\u{399}", 0x1FC3 => "\u{397}\u{399}", 0x1FC4 => "\u{389}\u{399}",
        0x1FC6 => "\u{397}\u{342}", 0x1FC7 => "\u{397}\u{342}\u{399}", 0x1FCC => "\u{397}\u{399}", 0x1FD2 => "\u{399}\u{308}\u{300}",
        0x1FD3 => "\u{399}\u{308}\u{301}", 0x1FD6 => "\u{399}\u{342}", 0x1FD7 => "\u{399}\u{308}\u{342}", 0x1FE2 => "\u{3A5}\u{308}\u{300}",
        0x1FE3 => "\u{3A5}\u{308}\u{301}", 0x1FE4 => "\u{3A1}\u{313}", 0x1FE6 => "\u{3A5}\u{342}", 0x1FE7 => "\u{3A5}\u{308}\u{342}",
        0x1FF2 => "\u{1FFA}\u{399}", 0x1FF3 => "\u{3A9}\u{399}", 0x1FF4 => "\u{38F}\u{399}", 0x1FF6 => "\u{3A9}\u{342}",
        0x1FF7 => "\u{3A9}\u{342}\u{399}", 0x1FFC => "\u{3A9}\u{399}", 0xFB00 => "\u{46}\u{46}", 0xFB01 => "\u{46}\u{49}",
        0xFB02 => "\u{46}\u{4C}", 0xFB03 => "\u{46}\u{46}\u{49}", 0xFB04 => "\u{46}\u{46}\u{4C}", 0xFB05 => "\u{53}\u{54}",
        0xFB06 => "\u{53}\u{54}", 0xFB13 => "\u{544}\u{546}", 0xFB14 => "\u{544}\u{535}", 0xFB15 => "\u{544}\u{53B}",
        0xFB16 => "\u{54E}\u{546}", 0xFB17 => "\u{544}\u{53D}",
    ];

    // spec 04 section 5
    private const MEILISEARCH_SYNONYMS = ['tv' => ['televizyon'], 'telefon' => ['cep', 'gsm']];
    private const MEILISEARCH_TYPO_DISABLED = ['türkiye', 'istanbul'];

    /** @var array<string, array<int, int>>|null */
    private static ?array $encoders = null;

    // --- case (spec 01) -----------------------------------------------------

    /** I -> ı, İ -> i, everything else -> standard lowercase. */
    public static function lower(string $s): string
    {
        Unicode::check($s, 'lower');
        if ($s === '') {
            return '';
        }
        $s = str_replace(['I', "\u{130}"], ["\u{131}", 'i'], self::nfcTr($s));

        // dropping U+0307 can expose a composable pair (spec 01 section 2.7)
        return Unicode::nfc(str_replace(self::DOT_ABOVE, '', self::lowerStd($s)));
    }

    /** i -> İ, ı -> I, everything else -> standard uppercase. */
    public static function upper(string $s): string
    {
        Unicode::check($s, 'upper');
        if ($s === '') {
            return '';
        }
        // spec 01 P4 holds by construction: upper works on lower's output
        $s = str_replace(['i', "\u{131}"], ["\u{130}", 'I'], self::lower($s));

        return Unicode::nfc(str_replace(self::DOT_ABOVE, '', self::upperStd($s)));
    }

    /** Title case that does not uppercase after an apostrophe or a digit. */
    public static function title(string $s): string
    {
        Unicode::check($s, 'title');
        if ($s === '') {
            return '';
        }
        $out = '';
        $atStart = true;
        foreach (Unicode::chars(self::nfcTr($s)) as $c) {
            if (in_array($c, self::APOSTROPHES, true)) {
                $out .= "'";
                $atStart = false;
                continue;
            }
            if ($c === self::DOT_ABOVE) {
                continue;
            }
            if (preg_match('/^\p{M}$/u', $c) === 1) {
                $out .= $c; // a combining mark belongs to the letter before it
                continue;
            }
            if (!Unicode::isLetter($c)) {
                $out .= $c;
                $atStart = !Unicode::isDigit($c);
                continue;
            }
            if ($atStart) {
                $out .= match ($c) {
                    'i' => "\u{130}",
                    "\u{131}" => 'I',
                    default => self::upperStd($c),
                };
                $atStart = false;
            } else {
                $out .= $c;
            }
        }

        return Unicode::nfc($out);
    }

    /** Comparison key; identical to fold() (spec 02 section 3.1). */
    public static function casefold(string $s, bool $diacritics = false): string
    {
        return self::fold($s, $diacritics);
    }

    // --- normalize (spec 02) ------------------------------------------------

    public static function nfc(string $s): string
    {
        return Unicode::nfc(Unicode::check($s, 'nfc'));
    }

    public static function nfd(string $s): string
    {
        return Unicode::nfd(Unicode::check($s, 'nfd'));
    }

    /** Strip invisible characters, unify punctuation, normalise whitespace. */
    public static function clean(
        string $s,
        ?string $form = 'NFC',
        bool $collapseSpaces = true,
        bool $trim = true,
        bool $directions = false,
        bool $keepZwnj = false,
    ): string {
        Unicode::check($s, 'clean');
        if ($s === '') {
            return '';
        }
        if ($directions) {
            $s = str_replace(self::DIRECTIONS, '', $s);
        }
        $s = str_replace($keepZwnj ? array_diff(self::ZERO_WIDTH, ["\u{200C}"]) : self::ZERO_WIDTH, '', $s);
        $s = str_replace(self::SOFT_HYPHEN, '', $s);
        // The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
        $s = strtr(Unicode::normalizeForm($s, $form), self::PUNCT_MAP);
        $s = str_replace(self::SPACES, ' ', $s);
        if ($collapseSpaces) {
            $s = implode(' ', (array) preg_split('/' . Unicode::SPACE_CLASS . '+/u', $s, -1, PREG_SPLIT_NO_EMPTY));
        }
        if ($trim) {
            $s = Unicode::strip($s);
        }

        return $s;
    }

    /** Fold to ASCII: fold_map(lower(NFC(s))); diacritics also drops Latin combining marks. */
    public static function fold(string $s, bool $diacritics = false): string
    {
        $s = self::lower($s);
        if ($s === '') {
            return '';
        }
        if ($diacritics) {
            $s = (string) preg_replace('/[\x{300}-\x{36F}]/u', '', Unicode::nfd($s));
        }

        // folding can expose a composable pair (û + U+0301, o + U+0308), so fold
        // again until nothing changes; a changing pass always composes, so it ends
        $out = Unicode::nfc(strtr($s, self::FOLD_MAP));
        while (($again = Unicode::nfc(strtr($out, self::FOLD_MAP))) !== $out) {
            $out = $again;
        }

        return $out;
    }

    /** URL/ID safe key. Apostrophes are dropped, not turned into a separator. */
    public static function slug(
        string $s,
        string $sep = '-',
        string $keep = '',
        ?int $maxLen = null,
        int $minLen = 1,
        ?string $form = 'NFC',
        bool $collapseSpaces = true,
        bool $trim = true,
        bool $directions = false,
        bool $keepZwnj = false,
    ): string {
        Unicode::check($sep, 'slug');
        Unicode::check($keep, 'slug');
        $s = self::fold(self::clean($s, $form, $collapseSpaces, $trim, $directions, $keepZwnj));
        if ($s === '') {
            return '';
        }
        $keepSet = array_flip(Unicode::chars($keep));
        $collapsed = [];
        foreach (Unicode::chars($s) as $c) {
            if ($c === "'" && !isset($keepSet[$c])) {
                continue;
            }
            if (!((strlen($c) === 1 && strspn($c, self::LOWER_ASCII . '0123456789') === 1) || isset($keepSet[$c]))) {
                $c = $sep;
            }
            if ($c === $sep && $collapsed !== [] && end($collapsed) === $sep) {
                continue;
            }
            $collapsed[] = $c;
        }
        $result = self::stripChars(implode('', $collapsed), $sep);

        if ($maxLen !== null && Unicode::length($result) > $maxLen) {
            $prefix = implode('', array_slice(Unicode::chars($result), 0, $maxLen));
            $cut = strrpos($prefix, $sep);
            $result = self::stripChars($cut !== false && $cut > 0 ? substr($prefix, 0, $cut) : $prefix, $sep);
        }

        return Unicode::length($result) >= $minLen ? $result : '';
    }

    /** Undo UTF-8 text decoded as latin-1/cp1252/cp1254/iso-8859-9; changes only when the score drops. */
    public static function fixMojibake(string $s): string
    {
        Unicode::check($s, 'fix_mojibake');
        if ($s === '') {
            return '';
        }
        for ($i = 0; $i < 2; $i++) {
            $candidate = self::repairPass($s);
            if ($candidate === $s) {
                break;
            }
            $s = $candidate;
        }

        return $s;
    }

    /** One-call pipeline (spec 02 section 6). */
    public static function normalize(
        string $s,
        ?string $form = 'NFC',
        bool $mojibake = false,
        bool $collapseSpaces = true,
        bool $trim = true,
        bool $fold = false,
        bool $stripDiacritics = false,
        bool $directions = false,
        bool $keepZwnj = false,
    ): string {
        Unicode::check($s, 'normalize');
        if ($s === '') {
            return '';
        }
        if ($mojibake) {
            $s = self::fixMojibake($s);
        }
        $s = self::clean($s, $form, $collapseSpaces, $trim, $directions, $keepZwnj);
        if ($fold || $stripDiacritics) {
            $s = self::fold($s, $stripDiacritics);
        }

        return $s;
    }

    // --- search (spec 04) ---------------------------------------------------

    /** search_key(t) = fold(lower(NFC(t))): ASCII lowercase, apostrophes kept. */
    public static function searchKey(string $token): string
    {
        Unicode::check($token, 'search_key');
        if ($token === '') {
            return '';
        }

        return self::fold(self::lower(Unicode::nfc($token)));
    }

    /** First 5 characters of searchKey(): a cheap baseline, not a stemmer. */
    public static function stemF5(string $token): string
    {
        $key = Unicode::chars(self::searchKey($token));

        return implode('', array_slice($key, 0, 5));
    }

    /**
     * [display, key, stem] per token; tokens of one character are dropped.
     *
     * @return list<array{0: string, 1: string, 2: string}>
     */
    public static function searchTokens(string $text): array
    {
        Unicode::check($text, 'search_tokens');
        $tokens = [];
        $current = '';
        foreach (Unicode::chars(Unicode::nfc($text)) as $ch) {
            if (Unicode::isAlnum($ch) || in_array($ch, self::APOSTROPHES, true)) {
                $current .= $ch;
                continue;
            }
            self::emit($tokens, $current);
            $current = '';
        }
        self::emit($tokens, $current);

        return $tokens;
    }

    /**
     * Word, number and punctuation tokens with code point offsets (spec 07).
     *
     * @return list<array{0: string, 1: int, 2: int, 3: string}>
     */
    public static function tokenize(string $s): array
    {
        Unicode::check($s, 'tokenize');
        $chars = Unicode::chars($s);
        $n = count($chars);
        $out = [];
        $i = 0;
        while ($i < $n) {
            $c = $chars[$i];
            if (self::isWhiteSpace($c) || self::isFormat($c)) {
                $i++;
                continue;
            }
            if (!self::inRun($c)) {
                $out[] = [$c, $i, $i + 1, 'punct'];
                $i++;
                continue;
            }
            $j = $i + 1;
            while ($j < $n) {
                $c = $chars[$j];
                $prev = $chars[$j - 1];
                $next = $chars[$j + 1] ?? '';
                $numberSep = ($c === '.' || $c === ',') && self::isNd($prev) && $next !== '' && self::isNd($next);
                $joiner = in_array($c, self::APOSTROPHES, true) && self::isLmn($prev) && $next !== '' && self::isLmn($next);
                if (!(self::inRun($c) || $numberSep || $joiner)) {
                    break;
                }
                $j++;
            }
            while (self::isFormat($chars[$j - 1])) {
                $j--;
            }
            $text = implode('', array_slice($chars, $i, $j - $i));
            $head = $text;
            foreach (array_slice($chars, $i, $j - $i) as $k => $ch) {
                if (in_array($ch, self::APOSTROPHES, true)) {
                    $head = implode('', array_slice($chars, $i, $k));
                    break;
                }
            }
            $kind = preg_match('/\p{L}/u', $head) === 1 ? 'word' : 'number';
            $out[] = [$text, $i, $j, $kind];
            $i = $j;
        }

        return $out;
    }

    /** Snowball Turkish stem (3.2.0) of one word after Turkish lowercasing (spec 08). */
    public static function stem(string $word): string
    {
        Unicode::check($word, 'stem');
        if ($word === '') {
            return '';
        }

        return (new Snowball\SnowballTurkishStemmer())->stemWord(self::lower($word));
    }

    /** Restores Turkish letters in ASCII-typed text (spec 09). */
    public static function deasciify(string $s): string
    {
        return Deasciify::deasciify($s);
    }

    private static function isWhiteSpace(string $c): bool
    {
        return preg_match('/^' . Unicode::SPACE_CLASS . '$/u', $c) === 1;
    }

    private static function isFormat(string $c): bool
    {
        return preg_match('/^\p{Cf}$/u', $c) === 1;
    }

    private static function isNd(string $c): bool
    {
        return preg_match('/^\p{Nd}$/u', $c) === 1;
    }

    private static function isLmn(string $c): bool
    {
        return preg_match('/^[\p{L}\p{M}\p{N}]$/u', $c) === 1;
    }

    private static function inRun(string $c): bool
    {
        return preg_match('/^[\p{L}\p{M}\p{N}\p{Cf}]$/u', $c) === 1;
    }

    /** @return array<string, mixed> settings ready to merge into a Meilisearch index */
    public static function meilisearchPreset(): array
    {
        return [
            'stopWords' => Data::stopwords(),
            'synonyms' => self::MEILISEARCH_SYNONYMS,
            'typoTolerance' => [
                'enabled' => true,
                'minWordSizeForTypos' => ['oneTypo' => 5, 'twoTypos' => 9],
                'disableOnWords' => self::MEILISEARCH_TYPO_DISABLED,
            ],
            'separatorToIndex' => ["'", '-'],
            'prefixSearch' => 'last',
        ];
    }

    // --- internals ----------------------------------------------------------

    /** NFC plus i + U+0307 -> İ, which NFC skips (U+0130 is a composition exclusion). */
    private static function nfcTr(string $s): string
    {
        return str_replace('i' . self::DOT_ABOVE, "\u{130}", Unicode::nfc($s));
    }

    /** Python str.lower(): simple mappings plus the Greek final sigma rule. */
    private static function lowerStd(string $s): string
    {
        if (Unicode::isAscii($s)) {
            return strtr($s, self::UPPER_ASCII, self::LOWER_ASCII);
        }
        $chars = Unicode::chars($s);
        $out = '';
        foreach ($chars as $i => $c) {
            $cp = Unicode::codePoint($c);
            if ($cp === 0x3A3) {
                $out .= self::isFinalSigma($chars, $i) ? "\u{3C2}" : "\u{3C3}";
            } else {
                $out .= Unicode::chr(Unicode::lowerCp($cp));
            }
        }

        return $out;
    }

    /** Python str.upper(): simple mappings plus the unconditional SpecialCasing expansions. */
    private static function upperStd(string $s): string
    {
        if (Unicode::isAscii($s)) {
            return strtr($s, self::LOWER_ASCII, self::UPPER_ASCII);
        }
        $out = '';
        foreach (Unicode::codePoints($s) as $cp) {
            $out .= self::SPECIAL_UPPER[$cp] ?? Unicode::chr(Unicode::upperCp($cp));
        }

        return $out;
    }

    /** @param list<string> $chars */
    private static function isFinalSigma(array $chars, int $i): bool
    {
        $j = $i - 1;
        while ($j >= 0 && preg_match(self::CASE_IGNORABLE, $chars[$j]) === 1) {
            $j--;
        }
        if ($j < 0 || preg_match(self::CASED, $chars[$j]) !== 1) {
            return false;
        }
        $n = count($chars);
        $j = $i + 1;
        while ($j < $n && preg_match(self::CASE_IGNORABLE, $chars[$j]) === 1) {
            $j++;
        }

        return $j === $n || preg_match(self::CASED, $chars[$j]) !== 1;
    }

    /** Python str.strip(chars): drop any code point of $set from both ends. */
    private static function stripChars(string $s, string $set): string
    {
        if ($set === '' || $s === '') {
            return $s;
        }
        $drop = array_flip(Unicode::chars($set));
        $chars = Unicode::chars($s);
        $start = 0;
        $end = count($chars);
        while ($start < $end && isset($drop[$chars[$start]])) {
            $start++;
        }
        while ($end > $start && isset($drop[$chars[$end - 1]])) {
            $end--;
        }

        return implode('', array_slice($chars, $start, $end - $start));
    }

    /** @param list<array{0: string, 1: string, 2: string}> $tokens */
    private static function emit(array &$tokens, string $current): void
    {
        $chars = Unicode::chars($current);
        while ($chars !== [] && in_array($chars[0], self::APOSTROPHES, true)) {
            array_shift($chars);
        }
        while ($chars !== [] && in_array(end($chars), self::APOSTROPHES, true)) {
            array_pop($chars);
        }
        if (count($chars) <= 1) {
            return;
        }
        $display = implode('', $chars);
        $key = self::searchKey($display);
        $tokens[] = [$display, $key, self::stemF5($key)];
    }

    /** @return array<string, array<int, int>> encoding => [code point => byte] for code points >= 0x80 */
    private static function encoders(): array
    {
        if (self::$encoders !== null) {
            return self::$encoders;
        }
        $latin1 = array_combine(range(0x80, 0xFF), range(0x80, 0xFF));
        $high = array_combine(range(0xA0, 0xFF), range(0xA0, 0xFF));
        $turkishHigh = array_diff_key($high, array_flip(self::TURKISH_BYTES)) + self::TURKISH_BYTES;

        return self::$encoders = [
            'latin-1' => $latin1,
            'cp1252' => $high + self::CP1252_HIGH,
            'cp1254' => $turkishHigh + array_diff_key(self::CP1252_HIGH, [0x17D => 0, 0x17E => 0]),
            'iso-8859-9' => array_diff_key($latin1, array_flip(self::TURKISH_BYTES)) + self::TURKISH_BYTES,
        ];
    }

    /** @param list<int> $cps */
    private static function mojiScore(array $cps): int
    {
        $score = 0;
        foreach ($cps as $cp) {
            if (($cp >= 0x80 && $cp <= 0x9F) || in_array($cp, self::MOJI_SCORE, true)) {
                $score++;
            }
        }

        return $score;
    }

    private static function decodable(int $cp): bool
    {
        if ($cp < 0x80) {
            return true;
        }
        foreach (self::encoders() as $table) {
            if (isset($table[$cp])) {
                return true;
            }
        }

        return false;
    }

    /** @param list<int> $segment */
    private static function repairSegment(array $segment): string
    {
        $best = Unicode::fromCodePoints($segment);
        $bestScore = self::mojiScore($segment);
        $encoders = self::encoders();
        foreach (self::MOJI_ENCODINGS as $encoding) {
            $raw = '';
            foreach ($segment as $cp) {
                if ($cp < 0x80) {
                    $raw .= \chr($cp);
                } elseif (isset($encoders[$encoding][$cp])) {
                    $raw .= \chr($encoders[$encoding][$cp]);
                } else {
                    continue 2;
                }
            }
            if (preg_match('//u', $raw) !== 1) {
                continue;
            }
            $score = self::mojiScore(Unicode::codePoints($raw));
            if ($score < $bestScore) {
                $best = $raw;
                $bestScore = $score;
            }
        }

        return $best;
    }

    private static function repairPass(string $s): string
    {
        $result = '';
        $segment = [];
        foreach (Unicode::codePoints($s) as $cp) {
            if (self::decodable($cp)) {
                $segment[] = $cp;
                continue;
            }
            if ($segment !== []) {
                $result .= self::repairSegment($segment);
                $segment = [];
            }
            $result .= Unicode::chr($cp);
        }
        if ($segment !== []) {
            $result .= self::repairSegment($segment);
        }

        return $result;
    }
}
