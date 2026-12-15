# trkit (PHP port)

English | [Türkçe](https://github.com/akiciemir/trkit/blob/main/packages/php/README.tr.md)

Turkish text hygiene for programmers: correct casing, normalization, slugs,
noun suffixes, number readings and search keys. Pure PHP ≥ 8.1, zero runtime
dependencies. Only `ext-json` and PCRE are used; `ext-mbstring` and `ext-intl`
are **not** required (NFC/NFD and case tables come from `data/unicode/nfc.json`).

```php
use TrKit\Text;
use TrKit\Suffix;
use TrKit\Numbers;

Text::lower('ISPARTA');                    // 'ısparta'  (strtolower would give 'isparta')
Text::upper('i');                          // 'İ'
Text::title("ankara'nın kitapları");       // "Ankara'nın Kitapları"
Text::casefold('IŞIK');                    // 'isik'
Text::slug('Çığlık Şöleni 2026!');         // 'ciglik-soleni-2026'
Text::slug('a b c', sep: '_');             // 'a_b_c'
Text::fixMojibake('Ã§iÃ§lÃ¼k');           // 'çiçlük'
Text::normalize('  IŞIK  ', fold: true);   // 'isik'
Suffix::add('kitap', 'acc');               // 'kitabı'
Suffix::add('Ankara', 'abl');              // "Ankara'dan"
Suffix::add('Ankara', 'abl', apostrophe: false); // 'Ankaradan'
Numbers::numwords(45);                     // 'kırk beş'
Text::searchKey('IŞIK');                   // 'isik'
Text::searchTokens("İstanbul'da");         // [["İstanbul'da", "istanbul'da", 'istan']]
Text::tokenize("İstanbul'da 1.000,50."); // [["İstanbul'da", 0, 11, 'word'], ['1.000,50', 12, 20, 'number'], ['.', 20, 21, 'punct']]
Text::stem('kitapları');                  // 'kitap'
Text::deasciify('Turkce karakterleri duzelt'); // 'Türkçe karakterleri düzelt'
Text::meilisearchPreset();                 // array ready for Meilisearch settings
```

API (all static):

- `TrKit\Text`: `lower upper title casefold nfc nfd clean fold slug fixMojibake normalize searchKey stemF5 searchTokens meilisearchPreset tokenize stem deasciify`.
  Options use named arguments in camelCase (`collapseSpaces`, `keepZwnj`, `maxLen`, `stripDiacritics`, ...),
  matching the snake_case `opts` of the spec.
- `TrKit\Suffix`: `add(string $word, string $kind, bool $apostrophe = true)`, `canonicalKind()`, `KINDS`.
  An unknown kind throws `InvalidArgumentException`.
- `TrKit\Numbers`: `numwords(int|string|float $n)` for -999 999 999..999 999 999.
- `TrKit\Data`: `exceptions abbreviations letters stopwords loadExceptions dataPath dataManifest specVersion unicodeVersion`.

## Install

With Composer (from this monorepo, as a path repository):

```json
{
    "repositories": [{"type": "path", "url": "packages/php"}],
    "require": {"akiciemir/trkit": "*"}
}
```

Without Composer:

```php
require 'packages/php/autoload.php';
```

## Tests and conformance

```powershell
cd packages\php
php tests\run.php                                   # unit + property tests, exit 0/1
php conformance\run.php                             # packaged vectors (data/)
php conformance\run.php --data ..\..\data --quiet   # repository vectors, exit code only
php conformance\run.php --module suffix --json      # one module, JSON report
```

`tests/run.php` needs no dependencies. PHPUnit is not used because it cannot be
installed offline; the runner prints the number of checks and exits non-zero on
any failure. The property pass is seeded with `mt_srand(0xC0FFEE)`.

The conformance runner follows spec 06: exit 0 when every record matches (or is
`xfail`), 1 on a real mismatch, 2 when a vector cannot be read or its spec
version differs.

Refresh the packaged data from the repository root with:

```powershell
python -X utf8 tools/sync_data.py php
```

## Known limits

- Character classes (`title`, `searchTokens`, the suffix capital check) use
  PCRE Unicode properties. PCRE2 10.44 knows Unicode 15, so letters added in
  Unicode 16 are not recognised as letters there. Case and NFC/NFD tables are
  Unicode 16.0.0.
- `form: 'NFKC'` / `'NFKD'` throw `InvalidArgumentException`: the packaged table
  has canonical mappings only.
- Python's `int()` reads digits of every script; here a number written in
  non-ASCII digits is read as 0 by `Suffix::add` and rejected by `numwords`.
- Input must be valid UTF-8; anything else throws `InvalidArgumentException`.
- `stem` embeds the Snowball 3.2.0 Turkish stemmer and runtime (`src/Snowball/`,
  BSD-3-Clause, see `src/Snowball/COPYING`); output matches libstemmer.
  The generated typed class constants (PHP 8.3 syntax) are written untyped so PHP 8.1 and 8.2 load them.
- `deasciify` uses Deniz Yüret's turkish.el decision lists (MIT, see
  `data/LICENSE-deasciify.txt` in the repository).

The specification is [`docs/spec/`](../../docs/spec/).
