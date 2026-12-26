# Spec 06 — Uyumluluk (conformance)

> Normatif. **SPEC_VERSION 1.0.0**
> Amaç: beş dilin **birebir aynı** çıktıyı vermesini CI'da kanıtlamak.

---

## 1. Model

```
data/vectors/*.json        ortak beklenen sonuçlar (tek doğruluk kaynağı)
      │
      ├── packages/python/conformance/run.py     ┐
      ├── packages/go/conformance/cmd/main.go    │  her biri aynı JSON'u okur
      ├── packages/js/conformance/run.mjs        │  ve kendi çıktısını üretir
      ├── packages/php/conformance/run.php       │
      └── packages/java/conformance/src/...      ┘
                                    │
                                    ▼
                     PASS / FAIL + liste + exit kodu
```

**Kural:** bir portun kendi testleri yeşil olsa bile **conformance yeşil
olmadan** o port "bitti" sayılmaz.

---

## 2. Vektör dosya biçimi

```json
{
  "spec": "1.0.0",
  "unicode": "16.0.0",
  "module": "case",
  "cases": [
    {"fn": "lower", "in": "IŞIK İSTANBUL", "out": "ışık istanbul"},
    {"fn": "upper", "in": "ışık",          "out": "IŞIK"},
    {"fn": "title", "in": "ığdır",         "out": "Iğdır", "xfail": false}
  ]
}
```

| Alan | Zorunlu | Anlam |
|---|---|---|
| `spec` | evet | `SPEC_VERSION` ile eşleşmeli |
| `unicode` | evet | port bunu `unicode_version()` ile bildirmeli |
| `module` | evet | `case` \| `normalize` \| `suffix` \| `numbers` \| `search` |
| `cases` | evet | en az 1 kayıt |
| `cases[].fn` | evet | modül içindeki fonksiyon adı |
| `cases[].in` | evet | girdi (suffix'te `[word, kind]`) |
| `cases[].out` | evet | beklenen çıktı |
| `cases[].opts` | hayır | seçenekli fonksiyonların anahtar kelime seçenekleri (`{"sep": "_"}` gibi) |
| `cases[].xfail` | hayır | `true` ise uyuşmazlık raporlanır ama CI kırmaz |
| `cases[].note` | hayır | insan okur için gerekçe |

> `opts` alanı 2026-10-15'te eklendi: seçenekli fonksiyonlar (`clean`, `slug`,
> `normalize`, `fold`) için vektörün seçenekleri taşıması gerekiyordu. Diğer
> portlar aynı alanı aynı anahtar adlarıyla kabul etmelidir.

`case` ve `normalize` modülleri **ayrı dosyalarda** tutulur
(`case.json`, `normalize.json`, `slug.json`, `mojibake.json`, `suffix.json`,
`numbers.json`, `search.json`) ki biri büyürse diğerleri etkilenmesin.

---

## 3. Runner sözleşmesi

Her dilde aynı arayüz:

```
trkit-conformance [--data <dizin>] [--module <ad>] [--json] [--quiet]
```

| Çıkış | Değer |
|---|---|
| stdout (insan) | `PASS case.json 412/412` / `FAIL suffix.json 1981/2010 (29 uyuşmazlık)` + ilk 20 fark |
| stdout (`--json`) | `{"module":"case","total":412,"passed":411,"failed":1,"xfail":0,"mismatches":[{"in":...,"expected":...,"actual":...}]}` |
| exit 0 | tüm kayıtlar geçti (veya yalnız `xfail`) |
| exit 1 | ≥1 gerçek uyuşmazlık |
| exit 2 | vektör okunamadı / şema hatası / sürüm uyuşmazlığı |

**Sıra deterministiktir**: kayıtlar dosyadaki sırada işlenir, farklar da o sırada
listelenir. Aynı veri → aynı rapor (CI'da diff okunabilir).

---

## 4. Hata çıktısı biçimi

```
FAIL data/vectors/suffix.json
  #2041  words.rol|acc   beklenen "rolü"    alınan "rolu"
  #2042  words.saat|abl   beklenen "saatinden" alınan "saatdan"
  ...
  1981/2010 eşleşti (98,55%)
```

Raporlayıcı **adı, ek türünü ve girdiyi** gösterir; böylece PR yorumunda
"hangi kelime bozuk" sorusu ekran görüntüsüne bakmadan cevaplanır.

---

## 5. CI entegrasyonu

```yaml
jobs:
  conformance:
    strategy:
      matrix:
        lang: [python, go, js, php, java]
    steps:
      - checkout
      - setup (dil özel)
      - run: <dil>in uyumluluk komutu
```

Ek olarak **`MANIFEST.json` eşleşmesi** her dilde ayrı bir iş olarak zorunludur
(spec 05 §2). Vektör güncellendi ama port güncellenmediyse CI kırılır.

---

## 6. Özellik testleri her dilde

Vektörler yalnız **bilinen** davranışı sabitler. Üretici özellikleri her dilde
bağımsız çalışır:

| Dil | Araç | Not |
|---|---|---|
| Python | `unittest` + `random.Random(0xC0FFEE)` fuzz (hypothesis opsiyonel) | sıfır dev bağımlılığı |
| Go | `testing.F` (`FuzzSuffix`, `FuzzLower`) | yerleşik fuzzer |
| JS | `node:test` + sabit tohumlu PRNG | `--experimental-test-coverage` |
| PHP | sıfır-bağımlılık `ConformanceMain` + PHPUnit (dev) | `mt_srand(0xC0FFEE)` |
| Java | JUnit 5 `@ParameterizedTest` + `java.util.Random(0xC0FFEE)` | sabit tohum |

Özellikler spec dosyalarında `P#` ile numaralandırılmıştır
(01 §6, 02 §7, 03 §15, 04 §7). **Her `P#` satırı en az bir test içerir.**

---

## 7. Yeni port yazarken sıra

1. `data/vectors/*.json` kopyasını oku — beklenen davranışın tamamı orada
2. `docs/spec/` oku — vektörün **neden** öyle olduğunu anla
3. `case` modülünü yaz (en basit, tüm portların referansı Python'dır)
4. `normalize` → `fold` → `slug`
5. `numbers` → `suffix` (veri dosyasını önce bağla, motor sonra)
6. `search` (mekanik)
7. `conformance` runner'ı yaz, yeşil olana kadar port'u **bitmiş sayma**
8. `MANIFEST.json` testini ekle
9. CI işini `.github/workflows/conformance.yml` matrisine ekle
