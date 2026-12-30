<?php

/**
 * Zero-dependency test suite: php tests/run.php (exit 0 on success, 1 on failure).
 * PHPUnit is not required; every check below is a plain assertion.
 */

declare(strict_types=1);

require dirname(__DIR__) . '/autoload.php';

use TrKit\Data;
use TrKit\Numbers;
use TrKit\Suffix;
use TrKit\Text;
use TrKit\Unicode;

$checks = 0;
$failures = [];

function ok(bool $condition, string $label): void
{
    global $checks, $failures;
    $checks++;
    if (!$condition) {
        $failures[] = $label;
    }
}

function eq(mixed $expected, mixed $actual, string $label): void
{
    ok($expected === $actual, $label . ': expected ' . json_encode($expected, JSON_UNESCAPED_UNICODE)
        . ', got ' . json_encode($actual, JSON_UNESCAPED_UNICODE));
}

function throws(callable $fn, string $class, string $label): void
{
    try {
        $fn();
        ok(false, "$label: no exception");
    } catch (Throwable $exc) {
        ok($exc instanceof $class, "$label: got " . get_class($exc));
    }
}

// --- case (spec 01) ---------------------------------------------------------
eq('ısparta', Text::lower('ISPARTA'), 'lower ISPARTA');
eq('istanbul', Text::lower('İSTANBUL'), 'lower İSTANBUL');
eq('i', Text::lower("i\u{307}"), 'lower decomposed İ');
eq('İ', Text::upper("i\u{307}"), 'upper decomposed İ');
eq('IŞIK', Text::upper('ışık'), 'upper ışık');
eq("Ankara'nın Kitapları", Text::title("ankara\u{2019}nın kitapları"), 'title apostrophe');
eq('123abc', Text::title('123abc'), 'title after digit');
eq('STRASSE', Text::upper('straße'), 'upper full mapping');
eq("οδο\u{3C2} \u{3C3}α", Text::lower('ΟΔΟΣ ΣΑ'), 'lower final sigma');
eq('isik istanbul', Text::casefold('IŞIK İSTANBUL'), 'casefold');
throws(static fn () => Text::lower("\xC3("), InvalidArgumentException::class, 'invalid UTF-8');

// --- normalize (spec 02) ----------------------------------------------------
eq('é', Text::nfc("e\u{301}"), 'nfc');
eq("I\u{307}", Text::nfd('İ'), 'nfd');
eq('한국어', Text::nfc(Text::nfd('한국어')), 'hangul round trip');
eq('Türkçe metin', Text::clean("  Türkçe \u{A0}  metin\u{200B}  "), 'clean');
eq("a\u{200C}b", Text::clean("a\u{200C}b", keepZwnj: true), 'clean keepZwnj');
eq('ab', Text::clean("a\u{202E}b", directions: true), 'clean directions');
eq("\u{10B}", Text::clean("c\u{AD}\u{307}"), 'clean removes the soft hyphen before NFC');
throws(static fn () => Text::clean('x', form: 'NFKC'), InvalidArgumentException::class, 'NFKC rejected');
eq('a la carte', Text::fold('à la carte', diacritics: true), 'fold diacritics');
eq('istanbulda-yagmur', Text::slug("İstanbul'da yağmur"), 'slug apostrophe');
eq('uzun', Text::slug('uzun başlık metni', maxLen: 8), 'slug maxLen');
eq('a_b_c', Text::slug('a b c', sep: '_'), 'slug sep');
eq('', Text::slug('ab', minLen: 3), 'slug minLen');
eq('çiçlük', Text::fixMojibake('Ã§iÃ§lÃ¼k'), 'mojibake latin-1');
eq('Şti', Text::fixMojibake('Åžti'), 'mojibake cp1252');
eq('Ärger', Text::fixMojibake('Ärger'), 'mojibake untouched');
eq('isik istanbul!', Text::normalize('  IŞIK   İSTANBUL!  ', fold: true), 'normalize fold');

// long input must stay linear: each of these took minutes when NFC spliced marks and emit() shifted arrays
$start = hrtime(true);
$long = str_repeat('çığ öğün ', 15000);
ok(Text::nfc(Text::nfd($long)) === $long, 'nfc of a long Turkish text');
$above = str_repeat("\u{301}", 50000);
$below = str_repeat("\u{316}", 50000);
ok(Text::nfd("x$above$below") === "x$below$above", 'canonical order of a long mark run');
eq([], Text::searchTokens(str_repeat("'", 100000)), 'searchTokens of apostrophes');
eq('bir', Numbers::numwords(str_repeat('1.', 50000) . '1'), 'numwords of a long dotted number');
ok(hrtime(true) - $start < 20e9, 'long input is linear');

// --- suffix (spec 03) -------------------------------------------------------
$pairs = [
    ['kitap', 'acc', 'kitabı'], ['ağaç', 'gen', 'ağacın'], ['ev', 'abl', 'evden'], ['kitap', 'loc', 'kitapta'],
    ['Ankara', 'abl', "Ankara'dan"], ['İstanbul', 'gen', "İstanbul'un"], ['TBMM', 'dat', "TBMM'ye"],
    ['NATO', 'dat', "NATO'ya"], ['2026', 'loc', "2026'da"], ['6.', 'acc', '6.'], ['göz', 'gen', 'gözün'],
    ['kitap', 'dim', 'kitabılar'], ['Ankara', 'abl', 'Ankaradan', false],
];
foreach ($pairs as $p) {
    eq($p[2], Suffix::add($p[0], $p[1], $p[3] ?? true), "suffix {$p[0]}|{$p[1]}");
}
eq('acc', Suffix::canonicalKind('belirtme'), 'kind alias');
eq('poss', Suffix::canonicalKind('iyelik'), 'kind alias');
throws(static fn () => Suffix::add('x', 'foo'), InvalidArgumentException::class, 'P7 unknown kind');
foreach (['kitap', 'ev', 'okul', 'ağaç', 'göz', 'kedi', 'köpek', 'masa'] as $w) {
    eq(Text::lower($w), Suffix::add($w, 'nom'), "P1 nom $w");
    eq(Suffix::add($w, 'dim'), Suffix::add(Suffix::add($w, 'poss'), 'plur'), "P2 dim $w");
}

// contract S1-S10
foreach ([
    ['S1 exact key', 'çan', 'acc', 'çanı'], ['S1 exact key', 'şu', 'dat', 'şuya'],
    ['S2', 'örgü', 'gen', 'örgünün'], ['S2', 'örgü', 'dat', 'örgüye'], ['S2', 'örgü', 'acc', 'örgüyü'], ['S2', 'örgü', 'poss', 'örgüsü'],
    ['S3', 'araba', 'ins', 'arabayla'], ['S3', 'Ankara', 'eq', "Ankara'yla"], ['S3', '6', 'ins', "6'yla"], ['S3', 'ev', 'ins', 'evle'],
    ['S4 proper', 'Zonguldak', 'gen', "Zonguldak'ın"], ['S4 proper', 'Kerkük', 'dat', "Kerkük'e"],
    ['S4 one syllable', 'üç', 'gen', 'üçün'], ['S4 one syllable', 'ok', 'acc', 'oku'],
    ['S4 nk', 'çelenk', 'acc', 'çelengi'], ['S4 nk', 'kepenk', 'gen', 'kepengin'],
    ['S5/S6', 'McDonald', 'gen', "McDonald'ın"], ['S6', 'YouTube', 'gen', "YouTube'nin"],
    ['S6', 'İSTANBUL', 'gen', "İSTANBUL'un"], ['S6', 'KİTAP', 'acc', "KİTAP'ı"],
    ['S7', 'Ahmet', 'plur', 'Ahmetler'], ['S7', 'Türk', 'plur', 'Türkler'], ['S7', 'TÜİK', 'plur', "TÜİK'ler"],
    ['S7', '1980', 'plur', "1980'ler"], ['S7', 'NATO', 'plur', "NATO'lar"],
    ['S7 dim', 'Ankara', 'dim', "Ankara'sılar"], ['S7 dim', 'TÜİK', 'dim', "TÜİK'iler"],
    ['S8', 'TÜİK', 'abl', "TÜİK'ten"], ['S8 NFD', "KI\u{307}TAP", 'acc', "KİTAP'ı"],
    ['S9', '6', 'nom', '6'], ['S9', 'TBMM', 'nom', 'TBMM'],
    ['S10', '3.14', 'nom', '3.14'], ['S10', '1.000', 'dat', "1.000'e"], ['S10', '1.234,5', 'gen', "1.234,5'ün"],
    ['S10 sign', '-6', 'dat', "-6'ya"],
] as [$rule, $word, $kind, $want]) {
    eq($want, Suffix::add($word, $kind), "$rule $word|$kind");
}
eq('Zonguldakın', Suffix::add('Zonguldak', 'gen', false), 'S4 proper without apostrophe');
eq('١٢', Suffix::add('١٢', 'nom'), 'S10 ASCII digits only');

// --- numbers ----------------------------------------------------------------
eq('kırk beş', Numbers::numwords(45), 'numwords 45');
eq('iki bin yirmi altı', Numbers::numwords(2026), 'numwords 2026');
eq('eksi yedi', Numbers::numwords(-7), 'numwords -7');
eq('kırk beş', Numbers::numwords('45,5'), 'numwords string');
eq('kırk beş', Numbers::numwords(45.9), 'numwords float');
throws(static fn () => Numbers::numwords(1_000_000_000), InvalidArgumentException::class, 'numwords range');
throws(static fn () => Numbers::numwords('abc'), InvalidArgumentException::class, 'numwords text');

// contract N1-N3
foreach ([
    ['1.000', 'bin'], ['1.234,5', 'bin iki yüz otuz dört'], ['1.5', 'bir'], ['1000.000', 'bin'], [' 45 ', 'kırk beş'],
    ['-5', 'eksi beş'], ['+5', 'beş'], ['-0', 'sıfır'], ['-1.000', 'eksi bin'],
] as [$in, $want]) {
    eq($want, Numbers::numwords($in), "numwords '$in'");
}
foreach (['1_000', '١٢', '5.', '.5', '+-5', '1e3', "5\xff"] as $bad) {
    throws(static fn () => Numbers::numwords($bad), InvalidArgumentException::class, 'numwords rejects ' . bin2hex($bad));
}

// an override section that PHP sees as a list must not wipe the shipped one
foreach ([[], ['0' => 'x']] as $override) {
    ok(count(Data::loadExceptions(['words' => $override])['words']) >= count(Data::exceptions()['words']), 'loadExceptions ' . json_encode($override));
}

// --- search (spec 04) -------------------------------------------------------
eq('isik', Text::searchKey('IŞIK'), 'P5 searchKey IŞIK');
eq('isik', Text::searchKey('ışık'), 'P5 searchKey ışık');
eq("istanbul'da", Text::searchKey("İSTANBUL'da"), 'searchKey apostrophe');
eq('kitab', Text::stemF5('kitabımızdan'), 'stemF5');
eq([["İstanbul'da", "istanbul'da", 'istan']], Text::searchTokens("İstanbul'da"), 'searchTokens');
eq(Text::meilisearchPreset(), Text::meilisearchPreset(), 'P6 preset deterministic');

// --- data: MANIFEST pins the four TOML files (spec 05 section 2) -------------
$manifest = Data::dataManifest();
eq(Data::specVersion(), $manifest['spec'], 'manifest spec');
eq('16.0.0', Data::unicodeVersion(), 'unicode version');
eq(4, count($manifest['files']), 'manifest file count');
foreach ($manifest['files'] as $file) {
    $path = Data::dataPath() . '/' . $file['path'];
    eq($file['sha256'], hash_file('sha256', $path), "sha256 {$file['path']}");
    eq($file['bytes'], filesize($path), "bytes {$file['path']}");
}
$version = (string) file_get_contents(Data::dataPath() . '/VERSION');
ok(str_contains($version, 'manifest-sha256=' . hash_file('sha256', Data::dataPath() . '/MANIFEST.json')), 'VERSION pins MANIFEST.json');
$root = dirname(__DIR__, 3) . '/data';
if (is_dir($root)) {
    foreach (['MANIFEST.json', 'VERSION', 'unicode/nfc.json'] as $name) {
        eq(hash_file('sha256', "$root/$name"), hash_file('sha256', Data::dataPath() . "/$name"), "packaged copy $name");
    }
}
eq('çe', Data::letters()['Ç'] ?? null, 'letters');
ok(in_array('acaba', Data::stopwords(), true), 'stopwords');
eq('X', Data::loadExceptions(['repair' => ['zz' => 'X']])['repair']['zz'], 'loadExceptions merge');
ok(!isset(Data::exceptions()['repair']['zz']), 'loadExceptions returns a copy');

// --- properties with a fixed seed (spec 06 section 6) -------------------------
$alphabet = preg_split('//u', 'abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789 \'-.,_'
    . "\u{200B}\u{AD}\u{2019}\u{2014}\u{130}\u{131}\u{307}", -1, PREG_SPLIT_NO_EMPTY);
mt_srand(0xC0FFEE);
$corpus = ['', 'I', 'İ', 'ı', 'i', 'ISPARTA', 'İSTANBUL', 'ışık'];
for ($n = 0; $n < 400; $n++) {
    $s = '';
    for ($len = mt_rand(0, 23); $len > 0; $len--) {
        $s .= $alphabet[mt_rand(0, count($alphabet) - 1)];
    }
    $corpus[] = $s;
}
foreach ($corpus as $i => $s) {
    $tag = "#$i " . json_encode($s);
    $lower = Text::lower($s);
    $upper = Text::upper($s);
    eq($lower, Text::lower($lower), "lower idempotent $tag");
    eq($upper, Text::upper($upper), "upper idempotent $tag");
    ok(!str_contains($upper, "\u{307}"), "upper has no U+0307 $tag");
    eq(Text::upper($s), Text::upper($lower), "upper(lower(x)) $tag");
    $title = Text::title($s);
    eq($title, Text::title($title), "title idempotent $tag");
    $folded = Text::fold($s);
    eq($folded, Text::fold($folded), "fold idempotent $tag");
    eq($folded, Text::casefold($s), "fold == casefold $tag");
    ok(preg_match('/[çğıöşüâîû]/u', $folded) === 0, "fold has no Turkish letters $tag");
    $clean = Text::clean($s);
    eq($clean, Text::clean($clean), "clean idempotent $tag");
    $slug = Text::slug($s);
    eq($slug, Text::slug($slug), "slug idempotent $tag");
    ok(preg_match('/^[\x00-\x7F]*$/', $slug) === 1, "slug is ASCII $tag");
    $key = Text::searchKey($s);
    eq($key, Text::searchKey($key), "searchKey idempotent $tag");
    $stem = Text::stemF5($s);
    eq($stem, Text::stemF5($stem), "stemF5 idempotent $tag");
    ok(strlen($stem) <= max(5, strlen($key)), "stemF5 length $tag");
    if ($i < 150) {
        $fixed = Text::fixMojibake($s);
        eq($fixed, Text::fixMojibake($fixed), "fixMojibake idempotent $tag");
    }
    foreach (array_keys(Suffix::KINDS) as $kind) {
        eq(Suffix::add($s, $kind), Suffix::add($s, $kind), "suffix deterministic $kind $tag");
    }
}
foreach (['lower', 'upper', 'title', 'clean', 'fold', 'casefold', 'slug', 'fixMojibake', 'normalize', 'nfc', 'nfd', 'searchKey', 'stemF5'] as $fn) {
    eq('', Text::$fn(''), "empty $fn");
}

eq([["İstanbul'da", 0, 11, 'word'], ['1.000,50', 12, 20, 'number'], ['.', 20, 21, 'punct']], Text::tokenize("İstanbul'da 1.000,50."), 'tokenize');
eq([], Text::tokenize(" \u{200B} "), 'tokenize skips space and format characters');
eq('kitap', Text::stem('KİTAPLARI'), 'stem lowercases first');
eq('', Text::stem(''), 'stem empty');
eq('Öpüşmeği çağrıştıran çatırtılar.', Text::deasciify('Opusmegi cagristiran catirtilar.'), 'deasciify');
eq('zaten Türkçe yazılmış', Text::deasciify('zaten Türkçe yazılmış'), 'deasciify keeps Turkish text');
throws(static fn () => Text::tokenize("\xFF"), InvalidArgumentException::class, 'tokenize rejects invalid UTF-8');
foreach ($corpus as $i => $s) {
    $tag = "#$i " . json_encode($s);
    $chars = Unicode::chars($s);
    $covered = array_fill(0, count($chars), false);
    $last = 0;
    foreach (Text::tokenize($s) as [$text, $start, $end, $kind]) {
        eq($text, implode('', array_slice($chars, $start, $end - $start)), "tokenize P1 $tag");
        ok($start >= $last && $end > $start, "tokenize P2 $tag");
        ok($kind !== 'punct' || $end - $start === 1, "tokenize P4 $tag");
        for ($k = $start; $k < $end; $k++) {
            $covered[$k] = true;
        }
        $last = $end;
    }
    foreach ($chars as $k => $ch) {
        ok($covered[$k] || preg_match('/^(' . Unicode::SPACE_CLASS . '|\p{Cf})$/u', $ch) === 1, "tokenize P3 $tag");
    }
    $de = Unicode::chars(Text::deasciify($s));
    eq(count($chars), count($de), "deasciify keeps length $tag");
    foreach ($chars as $k => $ch) {
        ok($ch === $de[$k] || str_contains('cgiosuCGIOSU', $ch), "deasciify only touches candidates $tag");
    }
}

foreach ($failures as $failure) {
    fwrite(STDERR, "FAIL $failure\n");
}
printf("%d checks, %d failed\n", $checks, count($failures));
exit($failures === [] ? 0 : 1);
