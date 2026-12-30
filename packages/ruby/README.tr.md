# trkit (Ruby portu)

[English](https://github.com/akiciemir/trkit/blob/main/packages/ruby/README.md) | Türkçe

Programcılar için Türkçe metin hijyeni: doğru büyük/küçük harf, normalleştirme,
slug, isim çekim ekleri, sayı okunuşları ve arama anahtarları. Saf Ruby ≥ 3.1,
çalışma zamanı bağımlılığı yok (yalnızca standart `json` kütüphanesi). NFC/NFD ve
harf tabloları `data/unicode/nfc.json` dosyasından gelir (Unicode 16.0.0); sonuçlar
kullandığınız Ruby'nin Unicode sürümüne bağlı değildir.

```ruby
require "trkit"

TrKit.lower("ISPARTA")                     # => "ısparta"  (String#downcase "isparta" verir)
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
TrKit.meilisearch_preset                   # => Meilisearch ayarlarına hazır Hash
```

API (`TrKit` modül fonksiyonları):

- harf ve normalleştirme: `lower upper title casefold nfc nfd clean fold slug fix_mojibake normalize`.
  Seçenekler, spec'teki snake_case adlarıyla anahtar kelime argümanlarıdır (`collapse_spaces:`,
  `keep_zwnj:`, `max_len:`, `strip_diacritics:` ...).
- `suffix(word, kind, apostrophe: true)`; türler ve takma adları `TrKit::Suffix::KINDS` içinde.
  Bilinmeyen tür `ArgumentError` fırlatır.
- `numwords(n)`: -999 999 999..999 999 999 arası (Integer, Float veya String).
- `search_key stem_f5 search_tokens meilisearch_preset tokenize stem deasciify`.
- `spec_version unicode_version data_manifest`; veri tabloları `TrKit::Data` içinde
  (`exceptions abbreviations letters stopwords load_exceptions`).

Girdi `String` olmalıdır; başka kodlamalar UTF-8'e çevrilir, geçersiz baytlar `ArgumentError`,
String olmayan değerler `TypeError` fırlatır.

## Kurulum

```sh
gem install trkit
```

veya Gemfile içinde: `gem "trkit"`.

## Testler ve uyumluluk

```sh
cd packages/ruby
ruby test/test_trkit.rb                              # birim + özellik testleri (minitest)
ruby conformance/run.rb                              # paketteki vektörler (data/)
ruby conformance/run.rb --data ../../data --quiet    # depo vektörleri, yalnızca çıkış kodu
ruby conformance/run.rb --module suffix --json       # tek modül, JSON rapor
```

Uyumluluk çalıştırıcısı spec 06'ya uyar: her kayıt eşleşirse (veya `xfail` ise) 0,
gerçek bir uyuşmazlıkta 1, vektör okunamaz ya da spec sürümü farklıysa 2 ile çıkar.

Paketteki veriyi depo kökünden yenilemek için:

```sh
python -X utf8 tools/sync_data.py ruby
```

## Bilinen sınırlar

- Karakter sınıfları (`title`, `search_tokens`, `tokenize`, ekteki büyük harf denetimi)
  Onigmo'nun Unicode özelliklerini kullanır ve Ruby'nin Unicode sürümünü izler (Ruby 3.4: 15.0);
  Unicode 16'da eklenen harfler orada harf sayılmayabilir. Harf ve NFC/NFD tabloları Unicode 16.0.0'dır.
- `form: "NFKC"` / `"NFKD"` `String#unicode_normalize` kullanır, Ruby'nin Unicode sürümünü izler.
- `numwords` ve `suffix` yalnızca ASCII rakamları okur. Sayı dizgisinde üçlü basamak grupları
  arasındaki noktalar binlik ayırıcıdır (`"1.000"` "bin" demektir).
- `stem`, Snowball 3.2.0 Türkçe kök bulucusunu kullanır; üretilmiş JS kodundan
  `tools/gen_ruby_snowball.py` ile Ruby'ye çevrilmiştir (BSD-3-Clause, bkz.
  `lib/trkit/snowball/COPYING`); çıktısı libstemmer ile aynıdır.
- `deasciify`, Deniz Yüret'in turkish.el karar listelerini kullanır (MIT, bkz. `LICENSE-deasciify.txt`).

Spesifikasyon: [`docs/spec/`](https://github.com/akiciemir/trkit/tree/main/docs/spec).
