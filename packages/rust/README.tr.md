# trkit (Rust)

[English](https://github.com/akiciemir/trkit/blob/main/packages/rust/README.md) | Türkçe

Rust için Türkçe metin hijyeni: Türkçe'ye duyarlı büyük/küçük harf, temizleme,
ASCII katlama, slug, mojibake onarımı, isim ekleri, sayılar, arama anahtarları,
kelimelere ayırma, kök bulma ve Türkçe karakter düzeltme.

trkit'in Rust portu, spec 1.0.0 / Unicode 16.0.0. Rust 1.80 veya üstünü ister;
hiç bağımlılığı yoktur.

## Kurulum

```sh
cargo add trkit
```

## Kullanım

```rust
trkit::lower("ISPARTA");              // "ısparta"
trkit::upper("istanbul");             // "İSTANBUL"
trkit::title("ankara'nın kitapları"); // "Ankara'nın Kitapları"
trkit::fold("Çığlık Şöleni");         // "ciglik soleni"
trkit::slug("Çığlık Şöleni 2026!");   // "ciglik-soleni-2026"
trkit::fix_mojibake("Ã§iÃ§ek");       // "çiçek"
trkit::search_key("İSTANBUL'da");     // "istanbul'da"

trkit::suffix("kitap", "acc")?;       // "kitabı"
trkit::suffix("araba", "acc")?;       // "arabayı"
trkit::suffix("araba", "poss")?;      // "arabası"
trkit::suffix("İstanbul", "acc")?;    // "İstanbul'u"
trkit::suffix("TBMM", "dat")?;        // "TBMM'ye"
trkit::SuffixKind::parse("çoğul")?;   // SuffixKind::Plural
trkit::numwords(2026)?;               // "iki bin yirmi altı"
trkit::numwords_str("1.234,5")?;       // "bin iki yüz otuz dört"

trkit::tokenize("İstanbul'da 1.000,50 TL."); // [Token { text: "İstanbul'da", start: 0, end: 11, kind: Word }, ...]
trkit::stem("kitapları");                    // "kitap" (Snowball Türkçe)
trkit::deasciify("Opusmegi cagristiran");    // "Öpüşmeği çağrıştıran"
```

Seçenek alan fonksiyonların bir seçenek yapısı alan `_with` biçimi vardır;
`Default` spec varsayılanlarını verir:

```rust
use trkit::{CleanOptions, NormalizeOptions, SlugOptions, SuffixOptions};

trkit::clean_with(s, &CleanOptions { collapse_spaces: false, keep_zwnj: true, ..Default::default() });
trkit::slug_with(s, &SlugOptions { sep: "_".into(), max_len: 40, ..Default::default() });
trkit::normalize_with(s, &NormalizeOptions { mojibake: true, fold: true, ..Default::default() });
trkit::suffix_with("Ankara", "abl", &SuffixOptions { apostrophe: false })?; // "Ankaradan"
```

Hatalar: `suffix`, bilinmeyen ek türünde veya `MAX_NUMBER`'ı (999 999 999)
aşan sayıda `Err` döner; `numwords` yalnız `MAX_NUMBER`'ı aşan sayıda,
`numwords_str` ayrıca sayı olmayan metinde. Başka
hiçbir fonksiyon hata döndürmez.

## Veri

Normatif veri (`data/*.toml`, JSON karşılıkları, Unicode tabloları ve
vektörler) `packages/rust/data` içine kopyalanır ve `include_str!` ile gömülür.
Depodaki `data/` klasörü değişince depo kökünden çalıştırın:

```sh
python -X utf8 tools/sync_data.py rust
```

`tests/manifest.rs`, paketteki TOML dosyalarını `MANIFEST.json` ile
karşılaştırır. `src/ucd.rs` içindeki genel kategori tablosunu
`tools/gen_rust_ucd.py` üretir.

## Testler ve uyumluluk

`packages/rust` içinden:

```sh
cargo test                                               # birim ve özellik testleri
cargo run --example conformance -- --data data           # paketteki vektörler
cargo run --example conformance -- --data ../../data     # depodaki vektörler
```

Çalıştırıcı `--data <klasör>` (varsayılan: paketteki kopya), `--module <ad>`
(tekrarlanabilir, ör. `--module suffix`), `--json` ve `--quiet` alır. Çıkış
kodları: 0 tüm kayıtlar eşleşti (ya da `xfail`), 1 en az bir uyuşmazlık, 2 bir
vektör dosyası okunamadı ya da doğrulanamadı.

## Bilinen sınırlar

- `Form` NFC, NFD ve none destekler. NFKC/NFKD uyumluluk tablolarını ister,
  bunlar gömülü değildir.
- Büyük/küçük harf gömülü Unicode 16.0.0 tablolarını, tam büyük harf
  eşlemelerini (`ß` -> `SS`) ve Yunanca son sigma kuralını kullanır. Harfin
  büyük/küçük harfli olup olmadığı standart kütüphanenin `Lowercase`/`Uppercase`
  özelliklerinden gelir; bunlar Rust sürümünün Unicode sürümünü izler.
- `suffix` yalnız isim eklerini işler. Bir kural motoru ve istisna tablosudur,
  biçimbilimsel çözümleyici değildir (spec 03 bölüm 14).
- `fix_mojibake`, tek bir parçada kodlamaları karışmış metni onarmaz
  (spec 02 bölüm 5.5).
- `stem_f5` beş karakterlik bir önektir, gerçek kök bulucu değildir.
- `stem` her zaman önce küçük harfe çevirir; Türkçe dışı kelimelerde garip
  kökler çıkabilir.
- `deasciify` istatistiksel bir karar listesidir (spec 09 §5): özel adlar ve
  yabancı kelimeler bozulabilir; zaten Türkçe olan harfler asla değişmez.

## Lisanslar

- Crate Apache-2.0 lisanslıdır.
- Gömülü Snowball kök bulucu (`src/snowball`, Snowball 3.2.0
  `algorithms/turkish.sbl` dosyasından üretildi) BSD-3-Clause lisanslıdır;
  bkz. `src/snowball/COPYING`.
- `data/json/deasciify.json` (`deasciify` karar listeleri) Deniz Yüret'in
  `turkish.el` dosyasından (emres/turkish-mode) türetilmiştir, MIT lisansı;
  bkz. `LICENSE-deasciify.txt`.
