# trkit

**Turkish text hygiene for programmers.** Correct casing, normalization,
slugging, noun suffixes and search preprocessing — in Python, Go, Rust,
JavaScript/TypeScript, PHP and Java. Zero runtime dependencies, one spec, one
set of test vectors, identical output everywhere.

> Spec v1.0.0, every port 0.5.0. Design notes: [`docs/PLAN.md`](docs/PLAN.md).

## Status

| Module | Python | Go | JS | PHP | Java | Rust |
|---|---|---|---|---|---|---|
| `case` (lower / upper / title / casefold) | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `normalize` (clean / fold / slug / mojibake) | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `suffix`, `numbers`, `search` | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `tokenize`, `stem`, `deasciify` | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |

"100%" = every record in `data/vectors/*.json` passes in this port's own
conformance runner (one `xfail` in `mojibake.json` is shared by all ports).
Ports stay unfinished until their own conformance run is green.

---

## Why this exists

Python gets Turkish wrong in three places, every single day:

```python
>>> "I".lower()
'i'                      # Turkish: 'ı'   ← silent data corruption
>>> "İ".lower()
'i̇'                # 'i' + COMBINING DOT ABOVE (U+0307)
>>> "ankara'nın".title()
"Ankara'Nın"            # Turkish: "Ankara'nın"
>>> "IŞIK".casefold()
'ışık'             # index key ≠ query key → search finds nothing
```

JavaScript has the right primitive but the wrong default:

```javascript
> "I".toLowerCase()                             // "i"  ✗
> "IŞIK".toLocaleLowerCase('tr')                 // "ışık" ✓ — you must remember
> "ankara'nın".replace(/\b\w/g, c => c.toUpperCase())  // "Ankara'Nın"  ✗
```

Go:

```go
strings.ToLower("IŞIK")                  // "işık"  ✗ (I→i, ı untouched)
strings.Title("ankara'nın kitapları")   // "Ankara'Nın Kitapları"  ✗
```

PHP:

```php
strtolower("IŞIK");                            // "IŞIK" — strtolower is ASCII-only!
mb_convert_case("IŞIK", MB_CASE_LOWER, "tr");  // "ışık"  ✓
```

Java:

```java
"I".toLowerCase();                                  // "i"  ✗
"I".toLowerCase(Locale.forLanguageTag("tr"));        // "ı"  ✓
"I".toLowerCase();                                   // "i"  ✗ again
```

The fix is never "remember the right call" — it's a library.

---

## What it does

```python
import trkit as tr

tr.lower("IŞIK İSTANBUL")          # "ışık istanbul"
tr.title("ankara'nın kitapları")   # "Ankara'nın Kitapları"
tr.slug("Çığlık Şöleni 2026!")     # "ciglik-soleni-2026"
tr.suffix("kitap", "acc")          # "kitabı"
tr.suffix("Ankara", "abl")         # "Ankara'dan"
tr.search_key("IŞIK")              # "isik"   (index and query, same function)
```

The same functions exist in every port, with the same names, the same defaults
and byte-identical output — enforced by a shared test-vector suite.

| Module | Does |
|---|---|
| `case` | Turkish-aware `lower` / `upper` / `title` / `casefold` |
| `normalize` | NFC, invisible-character cleanup, quote/dash unification, ASCII folding, `slug`, mojibake repair |
| `suffix` | noun suffixes: plural, possessive, case (`kitap → kitabın → kitaptan`) |
| `search` | `search_key`, F5 stemming, Meilisearch / SQLite FTS5 / MariaDB / Postgres recipes |

### Explicitly not

Full morphological analysis, lemmatization, POS tagging, verb conjugation,
spell checking. That is Zemberek's and Zeyrek's job — and
[Zemberek's last release was July 2019](https://github.com/ahmetaa/zemberek-nlp),
[Zeyrek is still alpha](https://pypi.org/project/zeyrek/). trkit is about how
text is *displayed and indexed*, not how it is *parsed*.

---

## Install

```
pip install trkit-aea              # Python >= 3.11, no dependencies
go get github.com/akiciemir/trkit/packages/go
npm install trkit-aea
composer require akiciemir/trkit
// Maven: io.github.akiciemir:trkit
cargo add trkit                    # Rust >= 1.80, no dependencies
```

## Documentation

| | |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | full implementation plan (5 languages, roadmap, risks) |
| [`docs/spec/`](docs/spec/) | **normative** behaviour specification — the contract every port implements |
| [Türkçe](#türkçe) | Turkish user guide (same file, below) |
| [`data/vectors/`](data/) | shared golden test vectors (language-independent JSON) |

## Contribute

Rules live in code, exceptions live in data. Adding a word that breaks a suffix
rule requires **no code**: add it to `data/exceptions.toml` and a line to
`data/vectors/suffix.json`. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

Apache-2.0 — see [`LICENSE`](LICENSE). Wikipedia-derived test vectors are
licensed separately (CC BY-SA 4.0) and marked as such.

---

# Türkçe

**Programcılar için Türkçe metin hijyeni.** Doğru büyük/küçük harf, normalizasyon,
slug üretimi, isim ekleri ve arama ön işleme — Python, Go, Rust, JavaScript/TypeScript,
PHP ve Java'da. Sıfır çalışma zamanı bağımlılığı, tek spec, tek test vektörü
kümesi, her yerde aynı çıktı.

> Spec v1.0.0, tüm portlar 0.5.0. Tasarım notları: [`docs/PLAN.md`](docs/PLAN.md).

## Durum

| Modül | Python | Go | JS | PHP | Java | Rust |
|---|---|---|---|---|---|---|
| `case` (lower / upper / title / casefold) | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `normalize` (clean / fold / slug / mojibake) | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `suffix`, `numbers`, `search` | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `tokenize`, `stem`, `deasciify` | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |

"%100" = bu portun kendi conformance çalıştırıcısında `data/vectors/*.json`
içindeki her kayıt geçiyor (`mojibake.json` içindeki bir `xfail` tüm portlarda
ortak). Kendi conformance koşusu yeşil olmayan port bitmiş sayılmaz.

---

## Neden var

Python Türkçeyi her gün üç yerde yanlış yapar:

```python
>>> "I".lower()
'i'                      # Turkish: 'ı'   ← silent data corruption
>>> "İ".lower()
'i̇'                # 'i' + COMBINING DOT ABOVE (U+0307)
>>> "ankara'nın".title()
"Ankara'Nın"            # Turkish: "Ankara'nın"
>>> "IŞIK".casefold()
'ışık'             # index key ≠ query key → search finds nothing
```

JavaScript'te doğru temel var ama varsayılan yanlış:

```javascript
> "I".toLowerCase()                             // "i"  ✗
> "IŞIK".toLocaleLowerCase('tr')                 // "ışık" ✓ — you must remember
> "ankara'nın".replace(/\b\w/g, c => c.toUpperCase())  // "Ankara'Nın"  ✗
```

Go:

```go
strings.ToLower("IŞIK")                  // "işık"  ✗ (I→i, ı untouched)
strings.Title("ankara'nın kitapları")   // "Ankara'Nın Kitapları"  ✗
```

PHP:

```php
strtolower("IŞIK");                            // "IŞIK" — strtolower is ASCII-only!
mb_convert_case("IŞIK", MB_CASE_LOWER, "tr");  // "ışık"  ✓
```

Java:

```java
"I".toLowerCase();                                  // "i"  ✗
"I".toLowerCase(Locale.forLanguageTag("tr"));        // "ı"  ✓
"I".toLowerCase();                                   // "i"  ✗ again
```

Çözüm "doğru çağrıyı hatırlamak" değil — kütüphane kullanmak.

---

## Ne yapar

```python
import trkit as tr

tr.lower("IŞIK İSTANBUL")          # "ışık istanbul"
tr.title("ankara'nın kitapları")   # "Ankara'nın Kitapları"
tr.slug("Çığlık Şöleni 2026!")     # "ciglik-soleni-2026"
tr.suffix("kitap", "acc")          # "kitabı"
tr.suffix("Ankara", "abl")         # "Ankara'dan"
tr.search_key("IŞIK")              # "isik"   (index and query, same function)
```

Aynı fonksiyonlar her portta aynı adla, aynı varsayılanla ve bayt bayt aynı
çıktıyla bulunur — ortak test vektörü kümesi bunu zorunlu kılar.

| Modül | Yaptığı |
|---|---|
| `case` | Türkçe'ye duyarlı `lower` / `upper` / `title` / `casefold` |
| `normalize` | NFC, görünmez karakter temizliği, tırnak/çizgi birleştirme, ASCII katlama, `slug`, mojibake onarımı |
| `suffix` | isim ekleri: çoğul, iyelik, hâl (`kitap → kitabın → kitaptan`) |
| `search` | `search_key`, F5 gövdeleme, Meilisearch / SQLite FTS5 / MariaDB / Postgres tarifleri |

### Kapsam dışı

Tam morfolojik çözümleme, lemmatizasyon, POS etiketleme, fiil çekimi, yazım
denetimi. Bunlar Zemberek ve Zeyrek'in işi —
[Zemberek'in son sürümü Temmuz 2019](https://github.com/ahmetaa/zemberek-nlp),
[Zeyrek hâlâ alpha](https://pypi.org/project/zeyrek/). trkit metnin *nasıl
gösterildiği ve indekslendiği* ile ilgilenir, *nasıl ayrıştırıldığı* ile değil.

---

## Kurulum

```
pip install trkit-aea              # Python >= 3.11, no dependencies
go get github.com/akiciemir/trkit/packages/go
npm install trkit-aea
composer require akiciemir/trkit
// Maven: io.github.akiciemir:trkit
cargo add trkit                    # Rust >= 1.80, no dependencies
```

## Belgeler

| | |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | tam uygulama planı (5 dil, yol haritası, riskler) |
| [`docs/spec/`](docs/spec/) | **normatif** davranış spec'i — her portun uyguladığı sözleşme |
| [`README.md`](README.md) | İngilizce kullanım kılavuzu (yukarıda) |
| [`data/vectors/`](data/) | ortak altın test vektörleri (dilden bağımsız JSON) |

## Katkı

Kurallar kodda, istisnalar veride yaşar. Bir sonek kuralını bozan kelime
eklemek **kod gerektirmez**: `data/exceptions.toml` dosyasına kelimeyi,
`data/vectors/suffix.json` dosyasına bir satır ekleyin. Bkz.
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Lisans

Apache-2.0 — bkz. [`LICENSE`](LICENSE). Vikipedi'den türetilen test vektörleri
ayrı lisanslıdır (CC BY-SA 4.0) ve öyle işaretlenmiştir.
