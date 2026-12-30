# trkit (Ruby port)

English | [Türkçe](https://github.com/akiciemir/trkit/blob/main/packages/ruby/README.tr.md)

Turkish text hygiene for programmers: correct casing, normalization, slugs,
noun suffixes, number readings and search keys. Pure Ruby ≥ 3.1, zero runtime
dependencies (only the standard `json` library). NFC/NFD and case tables come
from `data/unicode/nfc.json` (Unicode 16.0.0), so results do not depend on the
Unicode version of your Ruby.

```ruby
require "trkit"

TrKit.lower("ISPARTA")                     # => "ısparta"  (String#downcase gives "isparta")
TrKit.upper("i")                           # => "İ"
TrKit.title("ankara'nın kitapları")        # => "Ankara'nın Kitapları"
TrKit.casefold("IŞIK")                     # => "isik"
TrKit.slug("Çığlık Şöleni 2026!")          # => "ciglik-soleni-2026"
TrKit.slug("a b c", sep: "_")              # => "a_b_c"
TrKit.fix_mojibake("Ã§iÃ§lÃ¼k")           # => "çiçlük"
TrKit.normalize("  IŞIK  ", fold: true)    # => "isik"
TrKit.suffix("kitap", "acc")               # => "kitabı"
TrKit.suffix("araba", "acc")               # => "arabayı"
TrKit.suffix("araba", "poss")              # => "arabası"
TrKit.suffix("Ankara", "abl")              # => "Ankara'dan"
TrKit.suffix("Ankara", "abl", apostrophe: false) # => "Ankaradan"
TrKit.numwords(45)                         # => "kırk beş"
TrKit.search_key("IŞIK")                   # => "isik"
TrKit.search_tokens("İstanbul'da")         # => [["İstanbul'da", "istanbul'da", "istan"]]
TrKit.tokenize("İstanbul'da 1.000,50.")    # => [["İstanbul'da", 0, 11, "word"], ["1.000,50", 12, 20, "number"], [".", 20, 21, "punct"]]
TrKit.stem("kitapları")                    # => "kitap"
TrKit.deasciify("Turkce karakterleri duzelt") # => "Türkçe karakterleri düzelt"
TrKit.meilisearch_preset                   # => Hash ready for Meilisearch settings
```

API (module functions on `TrKit`):

- case and normalize: `lower upper title casefold nfc nfd clean fold slug fix_mojibake normalize`.
  Options are keyword arguments with the spec's snake_case names (`collapse_spaces:`, `keep_zwnj:`,
  `max_len:`, `strip_diacritics:`, ...).
- `suffix(word, kind, apostrophe: true)`; kinds and aliases are in `TrKit::Suffix::KINDS`.
  An unknown kind raises `ArgumentError`.
- `numwords(n)` for -999 999 999..999 999 999 (Integer, Float or String).
- `search_key stem_f5 search_tokens meilisearch_preset tokenize stem deasciify`.
- `spec_version unicode_version data_manifest`; the data tables are in `TrKit::Data`
  (`exceptions abbreviations letters stopwords load_exceptions`).

Input must be a `String`; other encodings are converted to UTF-8, invalid bytes raise `ArgumentError`,
anything that is not a String raises `TypeError`.

## Install

```sh
gem install trkit
```

or in a Gemfile: `gem "trkit"`.

## Tests and conformance

```sh
cd packages/ruby
ruby test/test_trkit.rb                              # unit + property tests (minitest)
ruby conformance/run.rb                              # packaged vectors (data/)
ruby conformance/run.rb --data ../../data --quiet    # repository vectors, exit code only
ruby conformance/run.rb --module suffix --json       # one module, JSON report
```

The conformance runner follows spec 06: exit 0 when every record matches (or is
`xfail`), 1 on a real mismatch, 2 when a vector cannot be read or its spec
version differs.

Refresh the packaged data from the repository root with:

```sh
python -X utf8 tools/sync_data.py ruby
```

## Known limits

- Character classes (`title`, `search_tokens`, `tokenize`, the suffix capital check) use
  Onigmo's Unicode properties, which follow the Unicode version of your Ruby (Ruby 3.4: 15.0),
  so letters added in Unicode 16 may not count as letters there. Case and NFC/NFD tables are
  Unicode 16.0.0.
- `form: "NFKC"` / `"NFKD"` use `String#unicode_normalize`, so they follow Ruby's Unicode version.
- `numwords` and `suffix` read ASCII digits only. In a number string, dots between groups of
  three digits are thousands separators (`"1.000"` is "bin").
- `stem` uses the Snowball 3.2.0 Turkish stemmer, translated to Ruby from the generated JS
  by `tools/gen_ruby_snowball.py` (BSD-3-Clause, see `lib/trkit/snowball/COPYING`); output
  matches libstemmer.
- `deasciify` uses Deniz Yüret's turkish.el decision lists (MIT, see `LICENSE-deasciify.txt`).

The specification is [`docs/spec/`](https://github.com/akiciemir/trkit/tree/main/docs/spec).
