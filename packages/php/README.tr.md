# trkit (PHP port)

[English](https://github.com/akiciemir/trkit/blob/main/packages/php/README.md) | Türkçe

Programcılar için Türkçe metin hijyeni: doğru büyük/küçük harf, normalizasyon,
slug, isim ekleri, sayı okunuşları ve arama anahtarları. Saf PHP ≥ 8.1, sıfır
çalışma zamanı bağımlılığı. Yalnızca `ext-json` ve PCRE kullanılır;
`ext-mbstring` ve `ext-intl` **gerekmez** (NFC/NFD ve harf tabloları
`data/unicode/nfc.json` dosyasından gelir).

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
Suffix::add('araba', 'acc');               // 'arabayı'
Suffix::add('araba', 'poss');              // 'arabası'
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

API (hepsi static):

- `TrKit\Text`: `lower upper title casefold nfc nfd clean fold slug fixMojibake normalize searchKey stemF5 searchTokens meilisearchPreset tokenize stem deasciify`.
  Seçenekler camelCase adlandırılmış argümanlarla geçilir (`collapseSpaces`, `keepZwnj`, `maxLen`, `stripDiacritics`, ...)
  ve spec'in snake_case `opts` anahtarlarıyla eşleşir.
- `TrKit\Suffix`: `add(string $word, string $kind, bool $apostrophe = true)`, `canonicalKind()`, `KINDS`.
  Bilinmeyen tür `InvalidArgumentException` fırlatır.
- `TrKit\Numbers`: `numwords(int|string|float $n)`, -999 999 999..999 999 999 aralığı için.
- `TrKit\Data`: `exceptions abbreviations letters stopwords loadExceptions dataPath dataManifest specVersion unicodeVersion`.

## Kurulum

Composer ile (bu monorepo'nun projenizin yanındaki bir klonundan, path deposu olarak; `composer.json` kök dizindedir):

```json
{
    "repositories": [{"type": "path", "url": "../trkit"}],
    "require": {"akiciemir/trkit": "*@dev"}
}
```

Composer olmadan:

```php
require 'packages/php/autoload.php';
```

## Testler ve conformance

```powershell
cd packages\php
php tests\run.php                                   # unit + property tests, exit 0/1
php conformance\run.php                             # packaged vectors (data/)
php conformance\run.php --data ..\..\data --quiet   # repository vectors, exit code only
php conformance\run.php --module suffix --json      # one module, JSON report
```

`tests/run.php` bağımlılık istemez. PHPUnit kullanılmaz çünkü çevrimdışı
kurulamıyor; runner kontrol sayısını yazdırır ve herhangi bir hatada sıfır
olmayan kodla çıkar. Property turu `mt_srand(0xC0FFEE)` ile tohumlanır.

Conformance runner spec 06'yı izler: her kayıt eşleştiğinde (veya `xfail`)
çıkış 0, gerçek uyuşmazlıkta 1, bir vektör okunamadığında veya spec sürümü
farklı olduğunda 2.

Paketlenmiş veriyi depo kökünden şöyle yenileyin:

```powershell
python -X utf8 tools/sync_data.py php
```

## Bilinen sınırlar

- Karakter sınıfları (`title`, `searchTokens`, sonek büyük harf kontrolü) PCRE
  Unicode özelliklerini kullanır. PCRE2 10.44 Unicode 15 bilir; Unicode 16'da
  eklenen harfler orada harf sayılmaz. Harf ve NFC/NFD tabloları Unicode
  16.0.0'dır.
- `form: 'NFKC'` / `'NFKD'` `InvalidArgumentException` fırlatır: paketlenmiş
  tablo yalnızca kanonik eşlemeler içerir.
- Sayılar yalnızca ASCII `0-9`'dur: `numwords` diğer rakamları reddeder,
  `Suffix::add` onları sayı olarak okumaz.
- Giriş geçerli UTF-8 olmalıdır; başka her şey `InvalidArgumentException`
  fırlatır.
- `stem`, Snowball 3.2.0 Türkçe kök bulucusunu ve runtime'ını gömer
  (`src/Snowball/`, BSD-3-Clause, `src/Snowball/COPYING`); çıktı libstemmer ile aynıdır.
  Üretilen tipli sınıf sabitleri (PHP 8.3 sözdizimi) PHP 8.1 ve 8.2 yükleyebilsin diye tipsiz yazılır.
- `deasciify`, Deniz Yüret'in turkish.el karar listelerini kullanır (MIT, depodaki
  `data/LICENSE-deasciify.txt`).

Spec [`docs/spec/`](../../docs/spec/).
