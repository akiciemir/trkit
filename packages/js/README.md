# trkit (JavaScript port)

English | [Türkçe](https://github.com/akiciemir/trkit/blob/main/packages/js/README.tr.md)

Turkish text hygiene for programmers: correct casing, normalization, slugs,
noun suffixes and search keys. Zero runtime dependencies, Node.js >= 20,
CommonJS core with an ESM wrapper and bundled TypeScript types.

Implements trkit spec 1.0.0 (`docs/spec/`). Output is identical to the Python
reference on every shared vector in `data/vectors/`.

## Install

```sh
npm install trkit-aea
```

From this monorepo:

```sh
npm install ./packages/js
```

## Usage

ESM:

```js
import { lower, upper, title, slug, suffix, searchTokens } from 'trkit-aea';

lower('ISPARTA');                 // 'ısparta'   ('ISPARTA'.toLowerCase() -> 'isparta')
upper('i');                       // 'İ'
title("ankara'nın kitapları");    // "Ankara'nın Kitapları"
slug('Çığlık Şöleni 2026!');      // 'ciglik-soleni-2026'
suffix('kitap', 'acc');           // 'kitabı'
suffix('Ankara', 'abl');          // "Ankara'dan"
searchTokens("İstanbul'da");      // [["İstanbul'da", "istanbul'da", 'istan']]
```

CommonJS:

```js
const trkit = require('trkit-aea');

trkit.casefold('IŞIK');           // 'isik'
trkit.fixMojibake('Ã§iÃ§ek');     // 'çiçek'
trkit.numwords(45);               // 'kırk beş'
trkit.searchKey('IŞIK');          // 'isik'
```

### API

| Group | Functions |
|---|---|
| case | `lower(s)` `upper(s)` `title(s)` `casefold(s)` `APOSTROPHES` |
| normalize | `nfc(s)` `nfd(s)` `clean(s, opts)` `normalize(s, opts)` `fold(s, opts)` `slug(s, opts)` `fixMojibake(s)` |
| suffix | `suffix(word, kind, opts)` `canonicalKind(kind)` `SUFFIX_KINDS` `numwords(n)` |
| tokenize | `tokenize(s)` -> `[text, start, end, kind]`, code-point offsets, kind `word`/`number`/`punct` (spec 07) |
| stem | `stem(word)` -> Snowball Turkish stem of `lower(word)` (spec 08); `stem("") == ""` |
| deasciify | `deasciify(s)` -> restore `ç ğ ı ö ş ü`/`Ç Ğ İ Ö Ş Ü` in ASCII-typed text (spec 09) |
| search | `searchKey(t)` `stemF5(t)` `searchTokens(text)` `meilisearchPreset()` |
| data | `exceptions()` `abbreviations()` `letters()` `stopwords()` `loadExceptions(overrides)` `dataManifest()` `dataPath()` |
| meta | `SPEC_VERSION` `UNICODE_VERSION` |

Options are the optional last argument. Both camelCase and the spec's
snake_case keys work: `slug(s, { maxLen: 40 })` and `slug(s, { max_len: 40 })`
are the same call. A non-string input or an unknown suffix kind throws
`TypeError`.

## Tests and conformance

```sh
cd packages/js
npm test                                        # node --test
npm run conformance                             # vectors in packages/js/data
node conformance/run.mjs --data ../../data      # repository vectors
node conformance/run.mjs --module suffix --json
```

The runner follows spec 06: exit 0 when every case passes (or is `xfail`),
1 on a real mismatch, 2 when a vector file cannot be read or its spec version
differs from `SPEC_VERSION`.

## Data

The normative data lives in `data/` at the repository root. The package keeps
a synced copy in `packages/js/data/` and embeds the JSON into
`src/data.cjs`, so the runtime never touches the filesystem. After a data
change, run both steps and commit the result:

```sh
python -X utf8 tools/sync_data.py js
node packages/js/scripts/embed-data.cjs
```

`npm test` checks every packaged file against the `MANIFEST.json` sha256 and
checks that `src/data.cjs` matches the packaged JSON.

## Known limits

- `UNICODE_VERSION` reports the Unicode version of the Node.js ICU build
  (`process.versions.unicode`, for example `17.0.0` on Node 24), not the
  spec's 16.0.0. NFC/NFD come from `String.prototype.normalize`; the spec only
  pins the code points Turkish needs.
- Like the Python reference, `suffix(w, 'dim')` applies the rules to the
  accusative form and skips the exception table (`saat` gives `saatılar`).
- `stemF5` is a five-character truncation, not a stemmer (spec 04 section 3).

## Licenses

- trkit itself: Apache-2.0.
- `stem` vendors the Snowball 3.2.0 generated Turkish stemmer and JavaScript
  runtime (`src/snowball/`), **BSD-3-Clause**; see `src/snowball/COPYING`
  (Copyright 2001 Dr Martin Porter, 2004-2005 Richard Boulton, 2013 Yoshiki
  Shibukawa).
- `deasciify` uses `data/json/deasciify.json`, derived from Deniz Yüret's
  `turkish.el` (Emacs Turkish mode, https://github.com/emres/turkish-mode),
  **MIT**; see `LICENSE-deasciify.txt` (Copyright (C) 2006, 2010 Deniz Yüret).
