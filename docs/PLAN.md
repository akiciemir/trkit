# trkit — Uygulama Planı (master plan)

> Bu belge **neyin** yapılacağını söyler. Her modülün kesin kuralları
> `docs/spec/` altındaki normatif spesifikasyonlarda; o belgeler değişmeden
> hiçbir dil portu "bitti" sayılmaz.
>
> Durum (2026-12-05): altı port (Python, Go, JS, PHP, Java, Rust) 0.5.0, spec 1.0.0.

---

## 1. Yönetici özeti

**trkit**, Türkçe metinlerde günlük olarak kullanılan ve sıfır bağımlılıkla
"doğru" yapılması gereken dört işi yapan bir kütüphane ailesidir:

1. **case** — Türkçe-duyarlı büyük/küçük harf (`I`↔`ı`, `İ`↔`i`) ve title-case
2. **normalize** — NFC, görünmez karakter temizliği, kesme işareti birleştirme,
   ASCII katlama, slug üretimi, opsiyonel mojibake onarımı
3. **suffix** — isim ekleri (çoğul, iyelik, hâl) — Vikipedi `Ad` sütunuyla doğrulanır
4. **search** — arama ön-işleme (fold + F5 stemming) ve motor preset'leri

**Ne değildir:** tam morfolojik analizör değildir, fiil çekmez, Zemberek/Zeyrek'ın
yerine geçmez. Kapsam şişerse projenin bittiği nokta burasıdır (bkz. §3).

**Tek depoda 5 dil:** Python · Go · JavaScript/TypeScript · PHP · Java.
Hepsi aynı spesifikasyonu, aynı test vektörlerini, aynı istisna verisini uygular.
Uyumluluk (conformance) CI'da her dil için otomatik doğrulanır.

**Lisans:** Apache-2.0 (kod + veri).
**Python taban sürüm:** ≥ 3.11 (stdlib `tomllib` — ek bağımlılık yok).
**Unicode:** 16.0.0 (spec ile sabitlenir, §5.4).

---

## 2. Konumlandırma — rakip taraması (2026-10-15)

| Rakip | Ne yapar | Bakım durumu | Boşluğu |
|---|---|---|---|
| **Zemberek** (ahmetaa/zemberek-nlp) | Java, tam morfoloji + spell-check | 0.17.1, **2019-07**, "slow maintenance mode"; JVM bağımlılığı | 7 yıldır sürüm yok; morfoloji fazlası |
| **Zeyrek** (obulat/zeyrek) | Python, lemma + analiz | 0.1.3 **2022-12**, 0.1.4a0 **2024-07**, "alpha", API değişecek | alpha; `nltk` bağımlılığı; casing/fold yok |
| **Snowball (turkish)** | stemming | dil dosyası eski; kütüphane ayrı ayrı bakımsız | arama ön-işleme katmanı yok |
| **ICU / CLDR tr** | `toLocaleLowerCase("tr")` | güncel | sadece casing; fold/slug/suffix yok |
| **Elixir/Pascal deasciify** | tek iş | — | kapsam çok dar |
| `trnorm`, `turkish-text` (npm) | — | **PyPI/npm'de 404 → ad boş** | — |

**Sonuç:** casing/normalizasyon alanında güncel, sıfır bağımlılıklı, çok dilli
bir paket yok. `trkit` adı hem PyPI'da hem npm'de boş (yayın öncesi tekrar
doğrulanacak).

**Bizi yapan ayrım:** Zemberek "kelimenin ne olduğunu" bulur; trkit "bunu
kullanıcıya nasıl gösteririm / nasıl indekslerim" der. Morfoloji değil, **metin
hijyeni**.

---

## 3. Kapsam

### Yapılacak

- Türkçe-duyarlı `lower` / `upper` / `title` / `casefold` (+ `swapcase`? hayır)
- `normalize` (NFC, sıfır genişlik, NBSP, kesme işaretleri, tire/boşluk birleştirme)
- `fold` (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u, â→a, î→i, û→u)
- `slug`
- `fix_mojibake` (UTF-8→Latin-1/CP1252/CP1254 karışım onarımı)
- `suffix`: `plur gen dat abl loc eq ins acc poss dim` + Türkçe adları
- `numwords` (0–1.000.000 okunuş; `suffix`'in sayı kolu buna dayanır)
- `search_key`, `stem_f5`, `search_tokens`
- `meilisearch_preset`, SQLite FTS5 / MariaDB / Postgres tarifleri
- Türkçe stopword listesi (veri dosyası)

### YAPMA listesi (PR'da reddedilir)

- Tam morfolojik analiz / POS / lemmatizasyon → Zemberek'in alanı
- Fiil çekimi, zaman-kişi ekleri
- ML modeli, embedding, dilbilimsel çıkarım
- Cümle/bölüm ayrıştırma (segmentation) — v0.6'da tokenizer ile sınırlı giriş
- Deasciify — **sonra**, ayrı modül ve ayrı sürüm
- Türkçe yazım denetimi (spell-check)

### Kapsam dışı ama ileride (roadmap §12)

`deasciify` · `tokenizer` · `-stem` Snowball uyarlaması · `chunker`

---

## 4. Depo mimarisi

### 4.1 Tek depo (monorepo) + `git subtree split` ile yayın aynaları

Geliştirme tek depoda, yayın edilen her paket temiz bir yol adıyla dağıtılır.

```
C:\github\trkit                 ->  GitHub: akiciemir/trkit
├─ LICENSE                        Apache-2.0
├─ README.md                      EN (arama motoru için)
├─ CONTRIBUTING.md                "YAPMA listesi" dahil
├─ CODE_OF_CONDUCT.md             Contributor Covenant 2.1
├─ docs/
│  ├─ PLAN.md                     ← bu belge
│  ├─ tr/                         Türkçe kullanım dokümanı
│  │  ├─ KULLANIM.md
│  │  └─ EK-ORNEKLERI.md
│  └─ spec/                       NORMATİF — dil-bağımsız
│     ├─ 00-overview.md           kapsam, terimler, sürümleme
│     ├─ 01-case.md               §6.1
│     ├─ 02-normalize.md          §6.2
│     ├─ 03-suffix.md             §6.3  (en uzun belge)
│     ├─ 04-search.md             §6.4
│     ├─ 05-data.md               veri dosyası formatları
│     └─ 06-conformance.md        vektör formatı + runner sözleşmesi
├─ data/                          TEK DOĞRU KAYNAK — tüm diller bunu kullanır
│  ├─ VERSION                     "spec=1.0.0 data=<sha256>"
│  ├─ exceptions.toml             sözlük istisnaları
│  ├─ abbreviations.toml          kısaltma okunuşları
│  ├─ letters.toml                Türkçe harf adları (akronim okunuşu)
│  ├─ stopwords.tr.toml           arama stopword'ları
│  └─ vectors/                    altın test vektörleri (JSON)
│     ├─ case.json  normalize.json  slug.json  mojibake.json
│     ├─ suffix.json  numbers.json  search.json
│     └─ (MANIFEST.json data/ kökündedir — spec 05 §1, bu plan eskiydi)
├─ packages/
│  ├─ python/                     src/trkit/         -> PyPI: trkit
│  ├─ go/         (go.mod: github.com/akiciemir/trkit-go)
│  ├─ js/         (npm: trkit)
│  ├─ php/        (composer: akiciemir/trkit-php)
│  ├─ java/       (Maven: io.github.akiciemir:trkit)
│  └─ conformance/                vektör koşucu (her dil için runner)
├─ tools/
│  ├─ gen-spec-data.py            veri dosyalarını üretir (dev-only, paketlenmez)
│  ├─ gen-unicode.py              UnicodeData.txt -> tablo üretimi (PHP NFC vb.)
│  └─ gen-wikipedia.py            dump -> vektör/doğrulama (nightly)
└─ .github/workflows/
   ├─ ci.yml                      tüm diller, PR için
   ├─ conformance.yml             vektör uyumluluk matrisi
   ├─ nightly-corpus.yml          Vikipedi doğrulama (PR'da değil)
   ├─ publish-python.yml / -go.yml / -npm.yml / -php.yml / -maven.yml
   └─ mirrors.yml                 subtree split -> ayna repoları
```

### 4.2 Neden monorepo (ve polyrepo ne zaman)

| Ölçüt | Monorepo | Polyrepo |
|---|---|---|
| Vektör/spec senkronu | tek commit, CI'da zorunlu | 5 kopya, kayma riski |
| Port PR'ları | aynı diff'te spec+2 dil | 5 PR, koordinasyon |
| Topluluk sahipliği | tek kapı | ayrı repo = ayrı bakımcı gerek |
| Dil başına release/tag | `python-v0.3.0` etiketi | serbest |

**Karar:** monorepo. Ayna repolar `git subtree split` ile üretilir (geçmiş korunur,
PR'ler upstream'e geri gönderilebilir). **Kriter:** bir portun ayrı bir topluluk/
bakımcı çekirse o paket ayrı repoya taşınır (polyrepo'ya geçiş tek karar).

### 4.3 Git / commit düzeni

- `main` korunur; her port kendi dalında: `feat/go-suffix`, `feat/php-nfc`
- Commit dili: **İngilizce** ( Conventional Commits: `feat(suffix): add -lAr buffer rule`)
- Her port PR'ı **iki şey içermek zorunda**: (a) uygulama, (b) `MANIFEST.json` sha256 eşleşmesi
- Sürüm etiketleri: `python-v0.3.0`, `go-v0.2.0`, ... (bileşik etiket)

---

## 5. Ortak çekirdek: veri katmanı

### 5.1 Tek doğruluk kaynağı

Kural, istisna ve vektör **bir kez** yazılır, her dil aynı dosyaları paketler:

| Dosya | Biçim | Boyut | Kim okur |
|---|---|---|---|
| `exceptions.toml` | TOML 1.0 | ~40–120 KB | hepsi |
| `abbreviations.toml` | TOML | ~4 KB | hepsi |
| `letters.toml` | TOML | ~2 KB | hepsi |
| `stopwords.tr.toml` | TOML | ~6 KB | hepsi |
| `vectors/*.json` | JSON | ~200 KB | yalnız testler |

Paketleme yöntemi: Go `//go:embed`, Java `getResourceAsStream`, PHP dosya,
Node build-time gömme (JSON→JS), Python `importlib.resources`.

### 5.2 Sürüm kilidi (kayma koruması)

`data/VERSION`:
```
spec=1.0.0
unicode=16.0.0
manifest-sha256=<64 hex>
```

Her paket sabit olarak `trkit.__spec_version__` (veya karşılığı) dışa açar ve
`data/MANIFEST.json`'daki hash'leri karşılaştıran bir test içerir:

- Python: `tests/test_data_sync.py::test_manifest_matches`
- Go: `TestDataManifest`
- JS: `node:test` `data manifest matches`
- PHP: `DataManifestTest`
- Java: `DataManifestTest`

CI'da bu test **her dilde zorunlu**. Port güncellenmeyi unutursa kırılır.

### 5.3 `exceptions.toml` şeması (özet)

```toml
schema = 1
spec  = "1.0.0"

# 1) Kelime bazlı tam eklama — en güçlü, her zaman kazanır
[words.role]
acc = "rolü"          # rol -> rolü
plural = "rolleri"

# 2) Kelime bazlı tek eklama kısıtı
[softening_exempt]
"at" = ["acc", "gen"]     # at -> atı / atın (t->d yumuşaması olmaz)
"aç"  = ["acc"]           # aç -> açı (ç->c olmaz)

# 3) Çoklukta ünsüz tekrarı
[double_final]
oğul = "oğullar"

# 4) Tampon ünsüzünün atlanacağı kelimeler
[no_buffer]
"göz" = ["gen", "dat"]    # gözün, göze (tampon yutulur)

# 5) Düzeltme (mojibake / bozuk veri)
[repair]
"Ã§iÃ§lÃ¼k" = "şişlük"
```

### 5.4 Unicode sürümü

Spec, **Unicode 16.0.0**'ı sabitler. Portların dil-içi Unicode tabloları
farklı sürümlerde olabilir (Go 1.2x, JDK, ICU). Bu yüzden:

1. Spec yalnız **Türkçe için gerekli** kod noktalarını tanımlar (ASCII + 12 Türkçe
   harf + birkağı) — tam Unicode eşleme tablosu değil.
2. `vectors/case.json` içinde "Türkçe ile ilgili" tüm kod noktaları için
   girdiler bulunur → bir dilin Unicode sürümü eskiyse CI kırılır.
3. `trkit.unicode_version()` her dilde döndürülebilir; test bunu doğrular.

---

## 6. Dil-bağımsız spesifikasyon özeti

Detay: `docs/spec/`. Burada her modülün çekirdek kuralı.

### 6.1 `case`

```
lower("IŞIK İSTANBUL")  -> "ışık istanbul"
upper("ışık")           -> "IŞIK"
casefold("İ")           -> "i"          (U+0130 -> i, birleşik nokta YOK)
casefold("ı")           -> "i"
title("ankara'nın kitapları") -> "Ankara'nın Kitapları"
title("ığdır")          -> "Iğdır"
```

Uygulama sırası: **NFC → özel eşleme → stdlib çağrısı**.
`İ→i`, `I→ı`, `i→İ`, `ı→I`. Kalan her şey standart `lower()/upper()`.
`title` kesme işaretinden sonrasını büyütmez (kelime-sınırı kuralı, §01).

### 6.2 `normalize`

```
clean(s)   : NFC + sıfır genişlik (U+200B..200D, FEFF, 2060) sil + NBSP/boşluk
             + kesme işaretleri (’ ʼ ´ ` → ') + tire/altçizgi normalizasyonu
fold(s)    : ç→c ğ→g ı→i ö→o ş→s ü→u â→a î→i û→u  (önce lower)
slug(s)    : lower → fold → ayraç dışı her şey "-" → tekilleştir → kırp
slug("Çığlık Şöleni 2026!") -> "ciglik-soleni-2026"
fix_mojibake(s): latin-1/cp1252/cp1254 bayt → UTF-8 denemesi + "mojibake skoru"
                düşüyorsa kabul et
```

### 6.3 `suffix` (en özgün kısım)

Arkifonem şablonları, ünlü uyumu, ünsüz yumuşaması/benzeşmesi, tampon ünsüzleri:

| Ek | Şablon | Örnek |
|---|---|---|
| `plur` | `-lAr` | kitap→kitaplar, ana→analar |
| `gen` | `-(n)In` | kitap→kitabın, baba→babanın |
| `dat` | `-(y)A` | kitap→kitaba, baba→babaya |
| `abl` | `-DAn` | kitap→kitaptan, ağaç→ağaçtan, ev→evden |
| `loc` | `-DAm` | kitap→kitapta, okul→okulda |
| `eq`/`ins` | `-lA` | kitap→kitapla, baba→babayla |
| `acc` | `-(y)I` | kitap→kitabı, Ankara→Ankara'yı |
| `poss` | `-(s)I` | ev→evi, Ankara→Ankara'sı |
| `dim` | — | kitap→kitap |

Kurallar: `A=a/e`, `I=ı/i/u/ü` (son ünlüye göre), `D=t` (sert ünsüzden: f s t k ç ş h p)
/ `d`, `(y)/(n)/(s)` yalnız ünlüyle biten kökte, yumuşama `kitap→kitabı`,
`ağaç→ağacın`, `ekmek→ekmeği`, `uç→ucu`. Sayılar okunuşla (`6→altı→altıya`),
kısaltmalar harf adlarıyla (`NATO→Nato→NATO'ya`). Geri kalan her şey
`exceptions.toml`'da. Fiil çekimi yok.

### 6.4 `search`

```
search_key(t) = fold(lower(NFC(t)))          # indeks ve sorgu AYNI fonksiyon
stem_f5(t)    = fold sonrası: len<=5 ? t : t[:5]
search_tokens(text) -> (display_token, search_key, stem)
meilisearch_preset() -> { stopWords, synonyms, typoTolerance }
sqlite/mariadb/postgres tarifleri -> metin olarak döner
```

---

## 7. Uyumluluk (conformance) altyapısı

Her dil `conformance` komutunu çalıştırabilir:

```
$ trkit-conformance --spec 1.0.0 --manifest data/MANIFEST.json
PASS case.json        412/412
PASS normalize.json    318/318
FAIL suffix.json      1981/2010   (29 mismatch)
  words.role|acc: expected "rolü", got "rolu"
exit 1
```

- Girdi/çıktı: JSON, sadece vektör dosyaları.
- Her dilde `packages/<lang>/conformance/` altında ince bir runner (~150 satır).
- CI: 5 dil × 1 iş = tek iş, matris çıktısı. Farklar tek bir raporda görünür.
- **Kural:** bir portun kendi vektörüyle %100 uyuşması zorunlu. Yeni davranış
  gerekiyorsa önce `data/vectors` güncellenir, sonra portlar.

---

## 8. Dil portları

Ortak kural: **çalışma zamanı bağımlılığı yok** (build-time araçları serbest).

### 8.1 Python — `packages/python` → PyPI `trkit`

- Düzen: `src/trkit/`, `py.typed`, `requires-python = ">=3.11"` (`tomllib`)
- Modüller: `_case.py _normalize.py _suffix.py _numbers.py _search.py _data.py`
- Build: `hatchling` (tek build bağımlılığı), `hatch build`, `twine check`
- Publish: **PyPI Trusted Publishing** (OIDC, token yok), `pypa/gh-action-pypi-publish`
- Test: `unittest` (sıfır dev bağımlılığı, her yerde çalışır) + isteğe bağlı `pytest`/`hypothesis`
- Lint/typing: `ruff check`, `mypy --strict` (CI zorunlu)
- CI matrisi: py 3.11/3.12/3.13/3.14 × {ubuntu, windows, macos}, coverage ≥ 90%
- Tuzak: `tomllib` yalnız okur — istisna verisini çalışma zamanında değiştirmek isteyen
  kullanıcı için `trkit.load_exceptions(dict)` API'si (kopya döner)

### 8.2 Go — `packages/go` → `github.com/akiciemir/trkit-go`

- `go 1.22+`, `module github.com/akiciemir/trkit-go`
- **Sıfır dış bağımlılık.** `golang.org/x/text` KULLANILMAZ (Türkçe casing elle tablo)
- API: `func Lower(string) string`, `func Title(string) string`, `func Slug(string, ...SlugOption) string`,
  `func Suffix(string, SuffixKind) (string, error)`, `func Numwords(int) string`, `func SpecVersion() string`
- `SuffixKind` typed const (`SuffixPlural`, `SuffixAblative`, ...) + `ParseSuffixKind(string)`
- Veri: `//go:embed data` (repo kökünden kopyalanır, `make sync-data`)
- Test: `go test` + **`FuzzLower` / `FuzzSuffix`** (Go'nun yerleşik fuzzer'ı = hypothesis yerine geçer)
- CI: go 1.22/1.23/1.24 × {ubuntu, windows, macos}; `go vet`, `staticcheck`
- Yayın: tag → proxy.golang.org otomatik; `pkg.go.dev` dokümanı

### 8.3 JavaScript/TypeScript — `packages/js` → npm `trkit`

- Çift çıktı: ESM + CJS (`exports` haritası), `types` gömülü `.d.ts`
- Derleme: `tsc` + küçük bir entry-point script'i (devDependency; runtime bağımlılığı yok)
- Veri: build sırasında JSON→JS gömme (`tools/embed.mjs`), runtime'da `fs` yok
- API: `lower upper title casefold normalize clean fold slug fixMojibake suffix numwords
  searchKey stemF5 searchTokens meilisearchPreset SPEC_VERSION`
- Yerel desteğin farkı: `toLocaleLowerCase('tr')` **doğru** çalışır; `title` elle yazılır
  (Intl.Segmenter'a bağımlı olmamak için karakter taraması tercih edilir, `Intl.Segmenter` opsiyon)
- Test: `node:test` (built-in) + `--experimental-strip-types` yok, sade TS→JS derle
- CI: node 20/22/24 × {ubuntu, windows, macos}
- Yayın: npm Trusted Publishing (OIDC, `NPM_TOKEN` yok), provenance attestation
- Yayın adı: **`@akiciemir/trkit`** (kapsamlı ad; karar 2026-10-15)

### 8.4 PHP — `packages/php` → Packagist `akiciemir/trkit-php`

- PSR-4 `TrKit\`, PHP ≥ 8.1, `ext-json` zorunlu
- **Zorunlu gerçek:** `ext-mbstring` gerekir (UTF-8 için). `ext-intl` **isteğe bağlı**:
  varsa `Normalizer` kullanılır, yoksa **kendi NFC/NFD tablomuz** çalışır
  (bkz. risk kaydı §13). Bu, "sıfır bağımlılık" hedefinin PHP'deki tek gerçek maliyetidir.
- NFC tablosu: `tools/gen-unicode.py` ile UnicodeData.txt'den üretilir, `data/unicode/nfc.php`
  olarak paketlenir (~60 KB). Üretici **build-time**, paket **runtime**.
- API: `TrKit\Text::lower(...)`, `TrKit\Suffix::add(string $word, string $kind): string`,
  `TrKit\Data::specVersion(): string` (statik sınıflar, PSR-4)
- Test: **PHPUnit bir bağımlılık olarak kabul edilir** (dev), ayrıca sıfır-bağımlılık
  `conformance.php` script'i
- CI: php 8.1–8.4 × ubuntu/windows, `composer validate`, `composer audit`
- Yayın: tag → GitHub Packages / Packagist (Composer VCS dağıtımı)

### 8.5 Java — `packages/java` → Maven Central `io.github.akiciemir:trkit`

- JDK 17+ (records, sealed interface, `switch` pattern), `java.text.Normalizer` JDK'de ✓
- `Locale.forLanguageTag("tr")` casing'i doğru verir; `title` elle
- API: `TrKit.lower(String)`, `TrKit.slug(String, SlugOptions)`,
  `TrKit.suffix(String, SuffixKind): String`, `TrKitSpec.VERSION`
- `module-info.java` (JPMS) + otomatik module name `trkit`
- Test: JUnit 5 (dev), + sıfır-bağımlılık `ConformanceMain`
- CI: JDK 17/21/23 × ubuntu/windows/macos; `maven-enforcer`, javadoc lint
- Yayın: `central-publishing-maven-plugin` (GPG imzalı, Trusted Publishing benzeri OIDC)
- `SuffixKind` enum; geçersiz tür → `IllegalArgumentException` (exception ≠ runtime error)

### 8.6 Sonraki portlar (öncelik sırasıyla)

| Dil | Zorluk | Not |
|---|---|---|
| **C# / .NET** | 1 gün | `CompareInfo` + `StringInfo`, en temiz API |
| **Rust** | 2 gün | `char::to_lowercase` + elle tablo; `unicode-normalization` **opsiyonel** |
| **Ruby** | 0,5 gün | `String#downcase` yerine kendi tablosu; `unicode_normalize` gerekir |
| **Kotlin / Scala** | 0,5 gün | Java portunun sarmalayıcısı |
| **Dart / Flutter** | 1 gün | `toLowerCase()` + elle |
| **Elixir** | 1 gün | ikili (binary) UTF-8, elle tablo |

---

## 9. Test stratejisi

| Katman | Araç | Kapsam |
|---|---|---|
| Altın vektörler | JSON + `unittest`/eşdeğeri | her kural, her dil |
| Özellik testleri (PR) | stdlib `random.Random(seed)` ile deterministik fuzz | idempotans, "çıktıda U+0307 yok", "slug'da Türkçe harf yok" |
| Özellik testleri (CI ek) | `hypothesis` (py), `Fuzz*` (go) | geniş tarama |
| Uyumluluk | `conformance` runner'ları | port ↔ port |
| ICU karşılaştırma | PyICU (yalnız test bağımlılığı) veya Node `toLocaleLowerCase('tr')` | `case` modülü |
| Vikipedi | nightly iş | `suffix` doğruluk yüzdesi |
| Kapsam (coverage) | py: coverage, go: `go test -cover`, js: `node --experimental-test-coverage`, php: `xdebug/pcov`, java: `jacoco` | satır ≥ 90%, dallanma ≥ 85% |

**Zorunlu özellikler** (hepsi her dilde):
1. `lower(lower(x)) == lower(x)` (idempotans)
2. `upper(lower(x))` çıktısında U+0307 yok
3. `casefold(x)` çıktısı ASCII'ye katlanmış ve ASCII
4. `slug(slug(x)) == slug(x)`
5. `fold(x)` içinde `ç ğ ı ö ş ü â î û` yok
6. `suffix(w,k)` çıktısı `fold`'u değiştirmez (ekler katlanınca aynı)
7. `clean(clean(x)) == clean(x)`
8. hiçbir fonksiyon girdiyi yerinde değiştirmez (immutable)

---

## 10. Vikipedi doğrulama hattı

**Amaç:** `suffix` motorunun gerçek doğruluğunu ölçmek.

```
gece 03:00 (cron, PR'da çalışmaz)
  → trwiki-latest-pages-articles.xml.bz2 indir (GEÇİCİ DİZİN, ASLA COMMIT EDİLMEZ)
  → {{Türkiye dilbilgisi}} / noun-infobox şablonlarından (Kök + Ad + Çoğul + hâller) parse
  → 50.000 çift üret
  → trkit ile karşılaştır → accuracy.json (oran + en kötü 200 hata)
  → PR aç: "corpus: %96,4 → %96,7 (+120 yeni istisna)"
  → yalnızca HATA ÖRNEKLERİ (kelime+ek çifti) commit edilir: data/vectors/suffix.corpus.json
```

**Lisans uyarısı (baştan yazılmış, sonra düzeltilmez):**
- Dump: Wikimedia CC BY-SA 4.0. **Veri seti repoya girmez.**
- Türetilmiş örnek dosyası de türetilmiş çalışma olduğu için **CC BY-SA 4.0** olur →
  `data/vectors/suffix.corpus.json` başına `LICENSE-CC-BY-SA.txt` + kaynak URL'i yazılır.
  Bu, Apache-2.0 ile uyumludur (ayrı dosya, açık lisans).
- TDK sözlüğünden **kelime listesi kopyalanmaz**. İstisna kelimeleri elle veya
  Vikipedi'den türetilir.

---

## 10.1 Benchmark — gerçek veriyle ölçüm

**Karar (2026-10-15):** performans ve arama kalitesi **kurgusal değil, gerçek
Türkçe metin** üzerinden ölçülür.

### 10.1.1 Seçilen kaynak

| Kaynak | Lisans | Boyut | Kullanım |
|---|---|---|---|
| **`ytu-ce-cosmos/Cosmos-Turkish-Corpus-v1.0`** (HuggingFace) | **CC BY-4.0** | 114 shard, ~200 MB/shard, ~15B token | **ana benchmark** |
| Türkçe Vikipedi dump | CC BY-SA 4.0 | ~4 GB sıkıştırılmış | suffix doğruluk korpusu |
| TNC (Turkish National Corpus) | erişim başvurusu | 50M sözcük | ileride (erişim zor) |

Cosmos korpusu seçildi çünkü: **CC BY-4.0 → share-alike yok** (Vikipedi'nin
CC BY-SA'sı test verisini repo'ya koymayı zorlaştırıyor), **gated değil**,
gerçek dağınık web metni (forums + haber + wiki), ve tek bir parquet shard'ı
(~200 MB) benchmark için yeterli.

### 10.1.2 Ne ölçülür

| Ölçüm | Yöntem | Hedef |
|---|---|---|
| **Throughput** | `lower` / `normalize` / `slug` için MB/s (tek çekirdek) | Python ≥ 8 MB/s, Go ≥ 200 MB/s |
| **Arama recall** | 20.000 gerçek sözcük indekslenir, **ASCII klavyeyle bozulmuş** 20.000 sorgu üretilir, `search_key` ile eşleşme oranı | **%100** (`IŞIK`↔`isik`) |
| **Arama recall (baseline)** | aynı set, `str.lower()`/ASCII katlama ile | beklenen **%0–5** (çöküşün kanıtı) |
| **Suffix doğruluk** | Vikipedi `Ad` sütunu | ≥ %95 |
| **Bellek** | 1M sözcüklük indeksinde tepe RSS | raporlanır |

Sorgu bozma senaryoları (gerçek kullanıcı hataları):

```
IŞIK        -> isik, ISIK, isik, Isik
İstanbul'da -> istanbul'da, ISTANBUL'DA
Çağrı       -> cagri, Cagri, çağri
ğüzel       -> guzel, GÜZEL
```

### 10.1.3 Repo'ya giren / girmeyen

| | |
|---|---|
| `data/corpus/sample.tr.txt` (~200 KB) | **commit edilir** — CC BY-4.0, kaynak + atıf zorunlu (`data/corpus/LICENSE-CC-BY-4.0.txt`) |
| `tools/bench/fetch_corpus.py` | shard'ı indirir, `$TMP` altında önbelleğe alır (**asla commit edilmez**) |
| `bench/results/*.json` | ölçüm çıktısı commit edilir (rakamlar README'ye yazılır) |

Bu ayrım sayesinde: PR'lar hızlı ve lisanslı, benchmark ise gerçek.

### 10.1.4 Ne zaman çalışır

| Zaman | Ne |
|---|---|
| PR | **yalnız** commit'li 200 KB örnek (`bench --quick`) — dakikalar |
| Gece (aynı cron) | tam shard + 1M sözcük (`bench --full`) → `bench/results/nightly.json` |
| Manuel | `workflow_dispatch` ile belirli bir dil için |

Benchmark **kırmızıya düşmez**, sadece rapor üretir; tek istisna: recall %100'ün
altına düşerse PR kırılır (bu bir regresyondur).

---

## 11. Sürümleme ve yayın

- **Takvim sürümleme** (`MAJOR.MINOR.PATCH`), tüm portlar aynı sürümü hedefler
  ama bağımsız yayınlanır: `python-v0.3.0`, `go-v0.2.0`
- Spec sürümü ayrı: `SPEC_VERSION = 1.0.0`. Port, ancak `SPEC_VERSION` uyumluysa
  "conforming" sayılır
- Kırıcı değişiklik → MAJOR; yeni ek/izin → MINOR; istisna düzeltmesi → PATCH
- **Yayın akışı (hepsi OIDC, gizli anahtar yok):**
  `tag → GitHub Actions → build + test + conformance → publish`
  PyPI: Trusted Publishing · npm: Trusted Publishing · Go: tag push ·
  Packagist: VCS · Maven: Central Publishing
- Deprecation politikası: bir `MAJOR` boyunca eski API çalışır, `DeprecationWarning`
  (diğer dillerde JSDoc `@deprecated` / `@Deprecated`)

---

## 12. Yol haritası (yan proje temposu, haftalık)

| # | Sürüm | İçerik | Kabul kriteri |
|---|---|---|---|
| **W1** | `spec/01` + py `0.1.0` | case modülü, altın vektörler, CI, ruff+mypy | İSTANBUL→istanbul, ISPARTA→ısparta, ığdır→Iğdır; coverage ≥90% |
| **W2** | py `0.2.0` | normalize, fold, slug, fix_mojibake + **PyPI yayını** | vectors %100; mojibake Vikipedia örneklerinde temiz |
| **W3-4** | py `0.3.0` | suffix motoru, `exceptions.toml` (elle ≥150 kelime), numwords | Vikipedi örneklemesinde ≥ %95; vektör %100 |
| **W5** | py `0.4.0` | search (`search_key`, F5, stopwords) + Meilisearch/SQLite/MariaDB preset'leri | Meilisearch'de "ISIK" → "ışık" gerçek indekste test edilir |
| **W6** | go `0.1.0` | case + normalize port, `//go:embed`, `Fuzz*` | conformance %100 |
| **W7** | go `0.2.0` | suffix port + arama | conformance %100 |
| **W8** | js `0.1.0` | ESM+CJS, TS tipleri, tüm modüller, npm yayını | conformance %100 |
| **W9** | php `0.1.0` | saf-PHP NFC tablosu + tüm modüller | conformance %100; `ext-intl` olmadan da geçer |
| **W10** | java `0.1.0` | JDK 17, JPMS, Maven Central | conformance %100 |
| **W11+** | `0.5.0` | tokenizer, `-stem`, `deasciify` | ... |
| **sonra** | | C#, Rust, Ruby, Dart | her biri conformance %100 |

**İki dönüm noktası:** W5 sonunda "PyPI'de gerçek kullanıcı var mı?" kontrolü.
W10 sonunda "5 dil aynı vektörde %100" → ilk duyuru (Hacker News, Reddit r/Turkish,
Türkçe yazılım toplulukları).

---

## 13. Risk kaydı

| # | Risk | Etki | Azaltma |
|---|---|---|---|
| R1 | PHP'de `ext-intl` yok → NFC zor | Yüksek | Kendi tablozumuz (build-time üretim) + iki yol |
| R2 | Unicode sürümü portlar arası farklı | Orta | spec yalnız Türkçe harfleri sabitler; `unicode_version()` testi |
| R3 | Suffix doğruluğu %100'e çıkmıyor | Yüksek | Kural değil veri: `exceptions.toml` + katkıcı akışı + nightly korpus |
| R4 | Kapsam şişmesi (morfoloji isteği) | Yüksek | CONTRIBUTING'de YAPMA listesi + "bu Zemberek'in işi" yanıt şablonu |
| R5 | Portlar arası kayma | Orta | `MANIFEST.json` sha256 + conformance CI |
| R6 | Tek bakımcı yanıp sönmesi | Orta | good first issue şablonları, veri katkısı kod gerektirmesin |
| R7 | Ad/alan adı çakışması (PyPI/npm) | Düşük | Publish öncesi kontrol; gerekirse `trkit-<ek>` |
| R8 | Go/JS'de "neden x/text kullanmadın?" itirazı | Düşük | README'de gerekçe: sıfır bağımlılık + 12 harflik tablo |
| R9 | Vikipedi dump'ı CI'da 5 GB | Düşük | nightly, tek iş, streaming parse, artifact yalnız örnek |
| R10 | Apache-2.0'nin MIT kadar "hızlı benimsenmesi" | Düşük | Patent koruması avantaj; README'de tek cümleyle |

---

## 14. Topluluk ve dokümantasyon

- **README (EN)** — SEO hedefi: "python turkish lowercase", "js turkish slug",
  "turkish stemmer". Üstte karşılaştırma tablosu: Python/JS/Go/PHP/Java neyi yanlış
  yapıyor → trkit ne yapıyor
- **README (TR)** — `docs/tr/KULLANIM.md`
- **good first issue şablonları** (otomatik üretilecek):
  1. `[data] exceptions.toml'a <kelime> ekle` (kod yok)
  2. `[vectors] <modül>.json'a test vektörü ekle`
  3. `[port] <dil> için conformance hatası düzelt`
- **CONTRIBUTING** — kurallar kodda, istisnalar veride; PR formatı; CI kapıları
- **SECURITY.md** — veri dosyası enjeksiyonu (ReDoS yok, dosya boyutu sınırı) notu

---

## 15. Kapalı kararlar (2026-10-15)

| # | Soru | Karar | Not |
|---|---|---|---|
| K1 | Repo nerede? | **`akiciemir/trkit`** | aynalar: `akiciemir/trkit-go`, `trkit-php`, `trkit-java` |
| K2 | npm adı | **`@akiciemir/trkit`** | kapsamlı ad; Python `trkit` ile aynı isim, npm'de ayrı |
| K3 | Benchmark gerçek veriyle mi | **Evet** — Cosmos Turkish Corpus (CC BY-4.0), §10.1 | 200 KB örnek commit, tam shard indirilir |
| K4 | Vikipedi korpusu nerede | **GitHub Actions, gece** (cron) | PR'ı yavaşlatmaz; sonuç PR'a özet olarak düşer |

Hâlâ açık (sonraki turda): benchmark'ın **hangi dillerde** kırmızıya düşeceği ve
`bench/results/` çıktısının README'ye hangi formatta işleneceği.

---

## Ek: Değişiklik günlüğü

| Tarih | Değişiklik |
|---|---|
| 2026-10-15 | Plan v1 yazıldı. Rakip taraması: Zemberek 2019'dan beri sürüm almıyor, Zeyrek alpha (2024). Kararlar: monorepo + subtree split, Apache-2.0, Python ≥3.11, Unicode 16.0.0. |
| 2026-10-15 | K1–K4 kararları: repo `akiciemir/trkit`, npm `@akiciemir/trkit`, benchmark **gerçek veriyle** (Cosmos Turkish Corpus, CC BY-4.0), Vikipedi korpusu gece CI'da. §10.1 benchmark bölümü eklendi. |
| 2026-10-15 | **W1+W2 kodlandı** (Python portu): `data/` (VERSION, MANIFEST, 4 TOML, 4 vektör), `packages/python` (`case` + `normalize`, 62 unittest, conformance runner), `tools/{gen_manifest,sync_data}.py`, `.github/workflows/ci.yml`. Sonuç: 104 vektörün 104'ü geçti, 1 xfail (belgelenmiş sınır). |
| 2026-10-15 | **Spec düzeltmeleri** (9 kayıt, her biri ölçümle kanıtlandı): (1) spec 01 §2.1 — U+0130 composition exclusion, NFC `i + U+0307`'yi birleştirmez; `case` modülü bu birleştirmeyi ve artan U+0307 silmesini kendisi yapar. (2) spec 01 §6 P4 — `lower(x).upper()` yerine `upper(lower(x)) == upper(x)`. (3) spec 01 §6 P6 — `I/i/ı/İ` için "platform ile birebir aynı" yazımı doğru değil (`ISPARTA → ısparta` zorunlu çiftiyle çelişiyordu). (4) spec 02 §2.1 — ZWNJ varsayılan **silinir**, `keep_zwnj=true` ile korunur. (5) spec 02 §5.2 — mojibake skor kümesinden `ç` çıkarıldı; `Ã§ → ç` onarımı skor-azalmaz kuralı yüzünden engelleniyordu. (6) spec 02 §5.4 — iki örnek satırı yanlış kod noktasıydı (`Ã§` gerçekte U+00E7; `Ä±Ã§ → ıç`). (7) spec 02 §4 — kesme işareti slug'da ayraç olmaktan çıkıp **silinir** (örnek tablosu kurala aykırıydı). (8) spec 05 §3 — TOML bare anahtar ASCII-only; Türkçe anahtarlar tırnaklı. (9) spec 06 §2 — seçenekli fonksiyonlar için vektörlere opsiyonel `opts` alanı. |
| 2026-11-30 | **W3+W5 kodlandı** (Python): `_suffix.py` (proper-noun apostrophe tüm eklerde, `abbreviations.toml` `suffix` alanı, milyon ölçeği), `_search.py` (`search_key`, `stem_f5`, `search_tokens`, `meilisearch_preset`), `exceptions.toml` 150 kelime, `suffix.json` 888 / `numbers.json` 28 / `search.json` 14 vektör, `tools/gen_vectors.py`, `tools/gen_data_json.py`, `tools/gen_unicode.py`, `tools/bench/` + 171 KB Cosmos örneği (CC BY-4.0). Spec 03 düzeltmesi: `İstanbul+acc = İstanbul'u`, `TBMM+dat = TBMM'ye`. Sonuç: 89 unittest OK, 1032/1032 vektör + 1 xfail; benchmark search_key %100, str.lower %0. |
