# trkit (Go)

Turkish text hygiene for Go: Turkish-aware casing, cleaning, ASCII folding,
slugs, mojibake repair, noun suffixes and search keys.

Go port of trkit, spec 1.0.0 / Unicode 16.0.0. It needs Go 1.22 or later and
has no dependencies outside the standard library (no `golang.org/x/text`).

## Install

```sh
go get github.com/akiciemir/trkit/packages/go
```

## Usage

```go
import trkit "github.com/akiciemir/trkit/packages/go"

trkit.Lower("ISPARTA")              // "ısparta"
trkit.Upper("istanbul")             // "İSTANBUL"
trkit.Title("ankara'nın kitapları") // "Ankara'nın Kitapları"
trkit.Fold("Çığlık Şöleni")         // "ciglik soleni"
trkit.Slug("Çığlık Şöleni 2026!")   // "ciglik-soleni-2026"
trkit.FixMojibake("Ã§iÃ§ek")       // "çiçek"
trkit.SearchKey("İSTANBUL'da")      // "istanbul'da"

s, err := trkit.Suffix("kitap", trkit.SuffixAccusative) // "kitabı", nil
s, err = trkit.Suffix("İstanbul", trkit.SuffixAccusative) // "İstanbul'u", nil
s, err = trkit.Suffix("TBMM", trkit.SuffixDative)         // "TBMM'ye", nil
k, err := trkit.ParseSuffixKind("çoğul")                   // SuffixPlural, nil
n, err := trkit.Numwords(2026)                             // "iki bin yirmi altı", nil

trkit.Tokenize("İstanbul'da 1.000,50 TL.") // []TokenizeToken{{"İstanbul'da",0,11,trkit.TokenWord}, ...}
trkit.Stem("kitapları")                    // "kitap" (Snowball Turkish)
trkit.Deasciify("Opusmegi cagristiran")    // "Öpüşmeği çağrıştıran"
```

Options are passed as an optional struct whose zero value is the default:

```go
trkit.Clean(s, trkit.CleanOptions{NoCollapse: true, KeepZWNJ: true})
trkit.Slug(s, trkit.SlugOptions{Sep: "_", MaxLen: 40})
trkit.Normalize(s, trkit.NormalizeOptions{Mojibake: true, Fold: true})
trkit.Suffix("Ankara", trkit.SuffixAblative, trkit.SuffixOptions{NoApostrophe: true}) // "Ankaradan"
```

API: `Lower`, `Upper`, `Title`, `Casefold`, `NFC`, `NFD`, `Clean`, `Normalize`,
`Fold`, `Slug`, `FixMojibake`, `Suffix`, `ParseSuffixKind`, `Numwords`,
`SearchKey`, `StemF5`, `SearchTokens`, `MeilisearchPreset`,
`Tokenize`, `Stem`, `Deasciify`, `SpecVersion`,
`UnicodeVersion`, and the data accessors `Exceptions`, `LoadExceptions`,
`Abbreviations`, `Letters`, `Stopwords`, `DataManifest`, `DataFS`, `DataPath`.

Errors: `Suffix` returns an error for an unknown kind or a number beyond
`MaxNumber` (999 999 999); `Numwords` for a number beyond `MaxNumber`. Nothing
else returns an error.

## Data

The normative data (`data/*.toml`, their JSON exports, the Unicode tables and
the vectors) is copied into `packages/go/data` and embedded with
`//go:embed data`. After a change in the repository `data/` directory, run from
the repository root:

```sh
python -X utf8 tools/sync_data.py go
```

`TestDataManifest` checks the embedded TOML files against `MANIFEST.json` and
the package copy against the repository copy.

## Tests and conformance

From `packages/go`:

```sh
go vet ./...
go test ./...                                    # unit, property and fuzz seed tests
go test -run=xxx -fuzz=FuzzSuffix -fuzztime=30s  # optional, real fuzzing
go run ./cmd/conformance --data data             # packaged vectors
go run ./cmd/conformance --data ../../data       # repository vectors
```

The runner takes `--data <dir>` (default: the embedded copy), `--module <name>`
(repeatable, e.g. `--module suffix`), `--json` and `--quiet`. Exit codes: 0 all
records matched (or were `xfail`), 1 at least one mismatch, 2 a vector file
could not be read or failed validation. `go run` reports any non-zero code as
1; build the binary (`go build ./cmd/conformance`) to see 2.

## Known limits

- `Form` supports NFC, NFD and none. NFKC/NFKD need the compatibility tables,
  which are not embedded; passing them panics.
- Casing uses the embedded Unicode 16.0.0 tables, the full uppercase mappings
  (`ß` -> `SS`) and the Greek final sigma rule. Letter and digit classes come
  from Go's `unicode` package, which may lag Unicode 16.0.0 for new code points.
- `Suffix` handles noun suffixes only. It is a rule engine plus an exception
  table, not a morphological analyser (spec 03 section 14).
- `FixMojibake` does not repair text that mixes encodings inside one segment
  (spec 02 section 5.5).
- `StemF5` is a five-rune prefix, not a real stemmer.
- `Stem` always lowercases first; it is a real stemmer but words outside
  Turkish may still produce odd roots.
- `Deasciify` is a statistical decision list (spec 09 §5): proper names and
  foreign words can be damaged; already-Turkish letters are never changed.

## Licenses

- The vendored Snowball stemmer (`internal/snowball`, `internal/turkish`,
  generated from Snowball 3.2.0 `algorithms/turkish.sbl`) is BSD-3-Clause;
  see `internal/snowball/COPYING` and `internal/turkish/COPYING`.
- `data/json/deasciify.json` (the `Deasciify` decision lists) is derived
  from Deniz Yüret's `turkish.el` (emres/turkish-mode), MIT license;
  see `LICENSE-deasciify.txt`.

---

# Türkçe

Go için Türkçe metin hijyeni: Türkçe'ye duyarlı büyük/küçük harf, temizleme,
ASCII katlama, slug, mojibake onarımı, isim ekleri ve arama anahtarları.

trkit'in Go portu, spec 1.0.0 / Unicode 16.0.0. Go 1.22 veya üstünü ister;
standart kütüphane dışında bağımlılığı yoktur (`golang.org/x/text` yok).

## Kurulum

```sh
go get github.com/akiciemir/trkit/packages/go
```

## Kullanım

```go
import trkit "github.com/akiciemir/trkit/packages/go"

trkit.Lower("ISPARTA")              // "ısparta"
trkit.Upper("istanbul")             // "İSTANBUL"
trkit.Title("ankara'nın kitapları") // "Ankara'nın Kitapları"
trkit.Fold("Çığlık Şöleni")         // "ciglik soleni"
trkit.Slug("Çığlık Şöleni 2026!")   // "ciglik-soleni-2026"
trkit.FixMojibake("Ã§iÃ§ek")       // "çiçek"
trkit.SearchKey("İSTANBUL'da")      // "istanbul'da"

s, err := trkit.Suffix("kitap", trkit.SuffixAccusative) // "kitabı", nil
s, err = trkit.Suffix("İstanbul", trkit.SuffixAccusative) // "İstanbul'u", nil
s, err = trkit.Suffix("TBMM", trkit.SuffixDative)         // "TBMM'ye", nil
k, err := trkit.ParseSuffixKind("çoğul")                   // SuffixPlural, nil
n, err := trkit.Numwords(2026)                             // "iki bin yirmi altı", nil

trkit.Tokenize("İstanbul'da 1.000,50 TL.") // []TokenizeToken{{"İstanbul'da",0,11,trkit.TokenWord}, ...}
trkit.Stem("kitapları")                    // "kitap" (Snowball Türkçe)
trkit.Deasciify("Opusmegi cagristiran")    // "Öpüşmeği çağrıştıran"
```

Seçenekler, sıfır değeri varsayılan olan isteğe bağlı bir struct ile geçilir:

```go
trkit.Clean(s, trkit.CleanOptions{NoCollapse: true, KeepZWNJ: true})
trkit.Slug(s, trkit.SlugOptions{Sep: "_", MaxLen: 40})
trkit.Normalize(s, trkit.NormalizeOptions{Mojibake: true, Fold: true})
trkit.Suffix("Ankara", trkit.SuffixAblative, trkit.SuffixOptions{NoApostrophe: true}) // "Ankaradan"
```

API: `Lower`, `Upper`, `Title`, `Casefold`, `NFC`, `NFD`, `Clean`, `Normalize`,
`Fold`, `Slug`, `FixMojibake`, `Suffix`, `ParseSuffixKind`, `Numwords`,
`SearchKey`, `StemF5`, `SearchTokens`, `MeilisearchPreset`,
`Tokenize`, `Stem`, `Deasciify`, `SpecVersion`, `UnicodeVersion`, ve veri
erişimcileri `Exceptions`, `LoadExceptions`,
`Abbreviations`, `Letters`, `Stopwords`, `DataManifest`, `DataFS`, `DataPath`.

Hatalar: `Suffix` bilinmeyen tür veya `MaxNumber` (999 999 999) üstü sayı için
hata döndürür; `Numwords` `MaxNumber` üstü sayı için. Başka hiçbir fonksiyon
hata döndürmez.

## Veri

Normatif veri (`data/*.toml`, JSON çıktıları, Unicode tabloları ve vektörler)
`packages/go/data` içine kopyalanır ve `//go:embed data` ile gömülür. Depo
`data/` dizininde bir değişiklikten sonra depo kökünden çalıştırın:

```sh
python -X utf8 tools/sync_data.py go
```

`TestDataManifest` gömülü TOML dosyalarını `MANIFEST.json` ile, paket kopyasını
da depo kopyasıyla karşılaştırır.

## Testler ve conformance

`packages/go` içinden:

```sh
go vet ./...
go test ./...                                    # unit, property and fuzz seed tests
go test -run=xxx -fuzz=FuzzSuffix -fuzztime=30s  # optional, real fuzzing
go run ./cmd/conformance --data data             # packaged vectors
go run ./cmd/conformance --data ../../data       # repository vectors
```

Runner `--data <dir>` (varsayılan: gömülü kopya), `--module <name>`
(tekrarlanabilir, ör. `--module suffix`), `--json` ve `--quiet` alır. Çıkış
kodları: 0 tüm kayıtlar eşleşti (veya `xfail`), 1 en az bir uyuşmazlık, 2 bir
vektör dosyası okunamadı veya doğrulamadan geçemedi. `go run` sıfır olmayan her
kodu 1 olarak bildirir; 2'yi görmek için ikiliyi derleyin
(`go build ./cmd/conformance`).

## Bilinen sınırlar

- `Form` NFC, NFD ve hiçbiri destekler. NFKC/NFKD uyumluluk tablolarını
  gerektirir; bunlar gömülü değildir, geçilirse panik olur.
- Büyük/küçük harf gömülü Unicode 16.0.0 tablolarını, tam büyük harf
  eşlemelerini (`ß` -> `SS`) ve Yunanca final sigma kuralını kullanır. Harf ve
  rakam sınıfları Go'nun `unicode` paketinden gelir; yeni kod noktalarında
  Unicode 16.0.0'ın gerisinde kalabilir.
- `Suffix` yalnızca isim eklerini işler. Morfolojik çözümleyici değil, kural
  motoru artı istisna tablosudur (spec 03 bölüm 14).
- `FixMojibake` tek segment içinde kodlamaları karışmış metni onarmaz
  (spec 02 bölüm 5.5).
- `StemF5` gerçek bir gövdeleyici değil, beş rune'luk önektir.
- `Stem` önce küçük harfe çevirir; gerçek bir gövdeleyicidir ama Türkçe
  dışı kelimelerde tuhaf kökler çıkabilir.
- `Deasciify` istatistiksel karar listesidir (spec 09 §5): özel adlar ve
  yabancı kelimeler bozulabilir; zaten Türkçe harfler değişmez.

## Lisanslar

- Gömülü Snowball gövdeleyicisi (`internal/snowball`, `internal/turkish`,
  Snowball 3.2.0 `algorithms/turkish.sbl` üretimi) BSD-3-Clause'dur;
  `internal/snowball/COPYING` ve `internal/turkish/COPYING` bakın.
- `data/json/deasciify.json` (`Deasciify` karar listeleri) Deniz Yüret'in
  `turkish.el`'inden (emres/turkish-mode) türetilmiştir, MIT lisansı;
  `LICENSE-deasciify.txt` bakın.
