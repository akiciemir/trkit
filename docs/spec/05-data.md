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
"rol"    = { acc = "rolü", plural = "rolleri" }
"saat"   = { abl = "saatinden" }     # yumuşama kuralı saati yakalamıyor
"kalp"   = { gen = "kalbi", abl = "kalbi", loc = "kalbinde" }
"top"    = { abl = "topu" }          # ince yuvarlak: p->d kaynaşmıyor
"oğul"   = { plural = "oğullar" }     # ünsüz tekrarı

# (2) Yumuşama muafiyeti — "at" -> "atı", ç->c olmaz
[softening_exempt]
"at" = ["acc", "gen"]
"ad" = ["acc", "gen"]
"aç" = ["acc"]
"uç" = ["gen"]          # ç->c olur (uç->ucun) ama buraya özel davranış

# (3) Tampon ünsüzü atlananlar — kökün ünlüsü yutulur
[no_buffer]
"göz"  = ["gen", "dat", "acc"]    # gözün, göze, gözü
"süt"  = ["dat", "gen", "acc"]    # süte, sütün, sütü
"su"   = ["acc"]                  # suyu (alternatif: usu -> bunu sadece ad olarak istersen)

# (4) Ünsüz tekrarı (çoğul) — anahtarlar TIRNAKLI olmalı (aşağıdaki not)
[double_final]
"oğul" = "oğullar"
"omuz" = "omuzlar"

# (5) Veri onarımı (bozuk/boşa çıkmış girdi)
[repair]
"Ã§iÃ§lÃ¼k" = "şişlük"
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
3. kelime kural motorundan geçer, `softening_exempt` / `no_buffer` uygulanır
4. çıktı bozuksa words varsa o kullanılır
```

### 3.2 Ekleme kuralları (PR kontrol listesi)

- Anahtar **küçük harf + fold** olmalı (`Çiğlik` → `ciglik`)
- Değer, **eklenmiş** tam kelimedir; ek ayrı yazılmaz (`"rolü"`, `"rolun"` değil)
- Türkçe karakterler korunur (veri insan tarafından okunacak)
- Her yeni kelime için `vectors/suffix.json` içine en az **bir** test satırı eklenir
  → CI kuralı: `exceptions.toml` değiştiyse `suffix.json` da değişmiş olmalı

---

## 4. `abbreviations.toml`

```toml
schema = 1

[abbr]
"TBMM" = "tebe emme emme"
"NATO" = "nato"
"ABD"  = "amerikan birleşik devletleri"
"TC"   = "tebe ce"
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
"F"  = "ef"
"G"  = "ge"
"Ğ"  = "ğe"
"H"  = "ha"
"I"  = "i"
"İ"  = "i"
"J"  = "ce"
"K"  = "ka"
"L"  = "el"
"M"  = "em"
"N"  = "ene"
"O"  = "o"
"Ö"  = "ö"
"P"  = "pe"
"Q"  = "kue"
"R"  = "er"
"S"  = "es"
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
