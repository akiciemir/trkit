# Spec 05 — Veri dosyaları

> Normatif. **SPEC_VERSION 1.0.0**

---

## 1. Tek doğruluk kaynağı

Kural **kodda**, istisna **veride**, test **vektörde** yaşar. Bir port yeni bir
kelime öğrenmek için kod değiştirmez; `data/exceptions.toml` güncellenir.

```
data/
├─ VERSION                 sürüm kilidi
├─ MANIFEST.json           dosya -> sha256
├─ exceptions.toml         sözlük istisnaları        (tüm portlar okur)
├─ abbreviations.toml      kısaltma okunuşları        (tüm portlar okur)
├─ letters.toml            Türkçe harf adları         (tüm portlar okur)
├─ stopwords.tr.toml       arama stopword'ları        (tüm portlar okur)
├─ unicode/                ÜRETİLMİŞ tablolar          (yalnız PHP/Java ihtiyacı)
│   └─ nfc.php / nfc.json
└─ vectors/                altın test vektörleri       (yalnız testler okur)
```

`data/VERSION`:

```
spec=1.0.0
unicode=16.0.0
manifest-sha256=<64 hex>
```

`manifest-sha256`, `MANIFEST.json` dosyasının kendi SHA-256'sıdır.

---

## 2. `MANIFEST.json` ve kayma koruması

```json
{
  "spec": "1.0.0",
  "unicode": "16.0.0",
  "generated": "2026-10-15T00:00:00Z",
  "files": [
    {"path": "exceptions.toml",     "sha256": "...", "bytes": 51234},
    {"path": "abbreviations.toml",  "sha256": "...", "bytes": 3141},
    {"path": "letters.toml",        "sha256": "...", "bytes": 1877},
    {"path": "stopwords.tr.toml",   "sha256": "...", "bytes": 2401}
  ]
}
```

**Kural:** her port kendi paketlediği kopyanın hash'ini doğrular.

| Dil | Test |
|---|---|
| Python | `tests/test_data_sync.py::test_manifest_matches` |
| Go | `TestDataManifest` |
| JS | `node --test test/data.test.mjs` |
| PHP | `DataManifestTest` |
| Java | `DataManifestTest` |

CI'da zorunlu. Port güncellemesi unutulursa PR kırılır.

Senkronizasyon `tools/sync-data.<lang>` ile yapılır (kopyala + hash yaz).

---

## 3. `exceptions.toml`

```toml
schema = 1
spec   = "1.0.0"

# (1) Tam eklama — kelimenin tamamı elle yazılır. EN GÜÇLÜ KURAL, her şeyi yener.
[words]
"su"     = { gen = "suyun", dat = "suya", acc = "suyu", poss = "suyu" }  # poss yalnız ünlüyle biten kökte yazılır
"rol"    = { gen = "rolün", dat = "role", abl = "rolden", acc = "rolü", plur = "roller" }  # uyum dışı
"kalp"   = { gen = "kalbin", dat = "kalbe", abl = "kalpten", loc = "kalpte", acc = "kalbi" }
"burun"  = { gen = "burnun", dat = "burna", abl = "burundan", acc = "burnu" }              # ünlü düşmesi

# (2) Yumuşama muafiyeti — çok heceli olup yumuşamayanlar (tek heceliler kuralda)
[softening_exempt]
"hukuk" = ["acc", "gen", "dat"]

# (3) Tampon atlananlar — 2026-12-26'dan beri kural motoru okumaz
[no_buffer]
"su"   = ["acc"]

# (4) Düzensiz çoğul — anahtarlar TIRNAKLI olmalı (aşağıdaki not)
[double_final]
"oğul" = "oğullar"

# (5) Veri onarımı (bozuk/boşa çıkmış girdi)
[repair]
"Ã§iÃ§lÃ¼k" = "çiçlük"
"Ä±"       = "ı"
```

### 3.1 Öncelik sırası (bir kelime birden fazla kurala girebilir)

> **TOML anahtar kuralı (2026-10-15):** TOML 1.0'da *bare* anahtarlar yalnız
> `A-Za-z0-9_-` kabul eder. `oğul` gibi Türkçe anahtarlar **tırnaklanmalıdır**
> (`"oğul" = "oğullar"`). Bu belgedeki ilk örnek bunu bare yazıyordu ve
> `tomllib` dosyayı reddediyordu.

```
1. repair
2. words[kelime][ek]        -> doğrudan döner, hiçbir kural çalışmaz
3. kelime kural motorundan geçer, `softening_exempt` uygulanır
4. çıktı bozuksa words varsa o kullanılır
```

### 3.2 Ekleme kuralları (PR kontrol listesi)

- Anahtar kelimenin **küçük harfli Türkçe yazımıdır** (`Çiğlik` → `çiğlik`); arama birebirdir
- Değer, **eklenmiş** tam kelimedir; ek ayrı yazılmaz (`"rolü"`, `"rolun"` değil)
- Türkçe karakterler korunur (veri insan tarafından okunacak)
- Her yeni kelime için `vectors/suffix.json` içine en az **bir** test satırı eklenir
  → CI kuralı: `exceptions.toml` değiştiyse `suffix.json` da değişmiş olmalı

---

## 4. `abbreviations.toml`

```toml
schema = 1

[abbr]
"TBMM" = "te be me me"
"NATO" = "nato"
"ABD"  = "amerikan birleşik devletleri"
"TC"   = "te ce"
"Dr"   = "doktor"
```

Kural: `abbreviations.toml`'da **varsa** harf-adı okunuşu kullanılır.
Yoksa ve kelime tümüyle büyük ASCII harflerden oluşuyorsa **harf adlarıyla**
okunur (spec 03 §7).

---

## 5. `letters.toml`

Türkçe alfabe harf adları (akronim okunuşu ve kullanıcıya gösterim için):

```toml
schema = 1
[letter]
"A"  = "a"
"B"  = "be"
"C"  = "ce"
"Ç"  = "çe"
"D"  = "de"
"E"  = "e"
"F"  = "fe"
"G"  = "ge"
"Ğ"  = "yumuşak ge"
"H"  = "he"
"I"  = "ı"
"İ"  = "i"
"J"  = "je"
"K"  = "ke"
"L"  = "le"
"M"  = "me"
"N"  = "ne"
"O"  = "o"
"Ö"  = "ö"
"P"  = "pe"
"Q"  = "kue"
"R"  = "re"
"S"  = "se"
"Ş"  = "şe"
"T"  = "te"
"U"  = "u"
"Ü"  = "ü"
"V"  = "ve"
"Y"  = "ye"
"Z"  = "ze"
"W"  = "ve"
"X"  = "eks"
```

---

## 6. `stopwords.tr.toml`

```toml
schema = 1
list = ["acaba", "ama", "ancak", ...]
```

Kaynak politikası: TDK sözlüğünden **kopyalanmaz**. Liste, Vikipedi en sık
kullanılan kelimeler ve elle seçimle oluşturulur. Kaynak satırı dosyanın
başında yorum olarak bulunur.

---

## 7. Üretilen Unicode tabloları

`data/unicode/` yalnız **PHP** için gereklidir (`ext-intl` yoksa kendi NFC
uygulaması). Üretici `tools/gen-unicode.py`:

```
UnicodeData.txt (https://www.unicode.org/Public/16.0.0/ucd/UnicodeData.txt)
  -> NFC birleştirme tablosu
  -> decomposed/cc composition tablosu
  -> data/unicode/nfc.json  (+ .php üretimi)
```

Kaynak lisansı: Unicode License File (LICENSE §4(d) ile uyumlu, NOTICE'e
yazılır). **Regenerate edilebilir** olduğu için repo'ya gömülür ama
`tools/gen-unicode.py` her zaman yeniden üretebilmelidir.

---

## 8. Veri dosyası güvenliği

| Ölçüt | Kural |
|---|---|
| Dosya boyutu | `exceptions.toml` > 2 MB ise hata (kötüye kullanım koruması) |
| Anahtar sayısı | > 100.000 ise hata |
| Şema | `schema` alanı yoksa **reddet** (sürüm uyuşmazlığı) |
| `spec` alanı | port'un `SPEC_VERSION`'ı ile eşleşmezse **uyarı + çalışma** (ileri uyum) |
| Deterministiklik | Aynı veri → aynı çıktı; sıralama **sözlük sırasına göre** (deterministik çıktı) |
