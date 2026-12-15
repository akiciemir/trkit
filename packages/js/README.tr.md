# trkit (JavaScript port)

[English](https://github.com/akiciemir/trkit/blob/main/packages/js/README.md) | Türkçe

Programcılar için Türkçe metin hijyeni: doğru büyük/küçük harf, normalizasyon,
slug, isim ekleri ve arama anahtarları. Sıfır çalışma zamanı bağımlılığı,
Node.js >= 20, CommonJS çekirdek, ESM sarmalayıcı ve paketlenmiş TypeScript
tipleri.

trkit spec 1.0.0'ı uygular (`docs/spec/`). Çıktı, `data/vectors/` içindeki her
ortak vektörde Python referansıyla aynıdır.

## Kurulum

```sh
npm install trkit-aea
```

Bu monorepo'dan:

```sh
npm install ./packages/js
```

## Kullanım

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

| Grup | Fonksiyonlar |
|---|---|
| case | `lower(s)` `upper(s)` `title(s)` `casefold(s)` `APOSTROPHES` |
| normalize | `nfc(s)` `nfd(s)` `clean(s, opts)` `normalize(s, opts)` `fold(s, opts)` `slug(s, opts)` `fixMojibake(s)` |
| suffix | `suffix(word, kind, opts)` `canonicalKind(kind)` `SUFFIX_KINDS` `numwords(n)` |
| tokenize | `tokenize(s)` -> `[text, start, end, kind]`, kod noktası konumları, tür `word`/`number`/`punct` (spec 07) |
| stem | `stem(word)` -> `lower(word)` sonrası Snowball Türkçe gövde (spec 08); `stem("") == ""` |
| deasciify | `deasciify(s)` -> ASCII yazılmış metinde `ç ğ ı ö ş ü`/`Ç Ğ İ Ö Ş Ü` harflerini geri yükler (spec 09) |
| search | `searchKey(t)` `stemF5(t)` `searchTokens(text)` `meilisearchPreset()` |
| data | `exceptions()` `abbreviations()` `letters()` `stopwords()` `loadExceptions(overrides)` `dataManifest()` `dataPath()` |
| meta | `SPEC_VERSION` `UNICODE_VERSION` |

Seçenekler isteğe bağlı son argümandır. Hem camelCase hem spec'in snake_case
anahtarları çalışır: `slug(s, { maxLen: 40 })` ile `slug(s, { max_len: 40 })`
aynı çağrıdır. Metin dışı giriş veya bilinmeyen sonek türü `TypeError` fırlatır.

## Testler ve conformance

```sh
cd packages/js
npm test                                        # node --test
npm run conformance                             # vectors in packages/js/data
node conformance/run.mjs --data ../../data      # repository vectors
node conformance/run.mjs --module suffix --json
```

Runner spec 06'yı izler: her durum geçtiğinde (veya `xfail`) çıkış 0, gerçek
uyuşmazlıkta 1, bir vektör dosyası okunamadığında veya spec sürümü
`SPEC_VERSION` ile farklı olduğunda 2.

## Veri

Normatif veri depo kökündeki `data/` dizininde yaşar. Paket, eşitlenmiş bir
kopyayı `packages/js/data/` içinde tutar ve JSON'u `src/data.cjs` içine gömer;
çalışma zamanı dosya sistemine hiç dokunmaz. Veri değişikliğinden sonra iki
adımı da çalıştırın ve sonucu commit edin:

```sh
python -X utf8 tools/sync_data.py js
node packages/js/scripts/embed-data.cjs
```

`npm test` her paket dosyasını `MANIFEST.json` sha256 değeriyle ve
`src/data.cjs` dosyasını paketlenmiş JSON ile karşılaştırır.

## Bilinen sınırlar

- `UNICODE_VERSION`, Node.js ICU derlemesinin Unicode sürümünü bildirir
  (`process.versions.unicode`, ör. Node 24'te `17.0.0`), spec'in 16.0.0'ını
  değil. NFC/NFD `String.prototype.normalize`'dan gelir; spec yalnızca Türkçenin
  ihtiyaç duyduğu kod noktalarını sabitler.
- Python referansı gibi `suffix(w, 'dim')` kuralları belirtme durumuna uygular
  ve istisna tablosunu atlar (`saat` -> `saatılar`).
- `stemF5` gerçek bir gövdeleyici değil, beş karakterlik kırpmadır
  (spec 04 bölüm 3).

## Lisanslar

- trkit'in kendisi: Apache-2.0.
- `stem`, Snowball 3.2.0 üretilen Türkçe gövdeleyiciyi ve JavaScript
  runtime'ını gömer (`src/snowball/`), **BSD-3-Clause**; bkz.
  `src/snowball/COPYING` (Copyright 2001 Dr Martin Porter, 2004-2005 Richard
  Boulton, 2013 Yoshiki Shibukawa).
- `deasciify`, Deniz Yüret'in `turkish.el`'inden (Emacs Türkçe modu,
  https://github.com/emres/turkish-mode) türetilen
  `data/json/deasciify.json`'u kullanır, **MIT**; bkz. `LICENSE-deasciify.txt`
  (Copyright (C) 2006, 2010 Deniz Yüret).
