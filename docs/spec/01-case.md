# Spec 01 — `case`

> Normatif. Bu belge bir uygulamanın "Türkçe büyük/küçük harf" davranışını
> tanımlar. Beş dil de aynı çıktıyı üretmek zorundadır.

**SPEC_VERSION bu modül için: 1.0.0 · Unicode: 16.0.0**

---

## 1. Giriş — neden özel

Standart Unicode büyük/küçük harf dönüşümü Türkçe için **üç ayrı yerde** yanlıştır:

| Girdi | Standart (Python `str.lower()`, `unicode.ToLower`) | Doğru |
|---|---|---|
| `I` | `i` | `ı` |
| `İ` (U+0130) | `i` + U+0307 (birleşik nokta) | `i` |
| `i` → upper | `I` | `İ` |

Ek olarak `str.title()` kesme işaretinden sonrasını da büyütür:
`"ankara'nın".title()` → `"Ankara'Nın"` ✗

---

## 2. Normatif kurallar

### 2.1 Ön işlem

Tüm fonksiyonlar girdiyi önce **NFC**'ye normalize eder. (NFC üretimi
`normalize()` içinde tanımlıdır, spec 02.)

```
casing(s) = NFC(s) + "i" + U+0307 -> U+0130   (Türkçe'ye özgü ekleme)
```

> **Düzeltme (2026-10-15, Python portu ölçümü):** `U+0130` Unicode'nin
> *composition exclusion* listesindedir; `unicodedata.normalize("NFC", "i" +
> U+0307)` **U+0130 üretmez**. Yani "NFC bunu tek kod noktasına indirger"
> cümlesi yanlıştır. Ayrıca bozuk girdilerde `U+0130 + U+0307` gibi
> "çift noktalı" diziler de oluşabilir.
>
> **Normatif kural:** `case` modülü `NFC`'den sonra `i + U+0307 → U+0130`
> birleştirmesini **kendisi** yapar ve çıktıda artan `U+0307` karakterlerini
> siler (Türkçe'de küçük/büyük harf çıktısı nokta üstünü taşımaz — özellik
> testi P2). `nfc()`/`nfd()` **saf** Unicode normalizasyonu olarak kalır ve bu
> ek birleştirmeyi yapmaz.

### 2.2 Özel eşleme tablosu (Türkçe)

| Kod noktası | Karakter | `lower` | `upper` | `casefold` |
|---|---|---|---|---|
| U+0049 | `I` | `ı` (U+0131) | `I` | `i` |
| U+0131 | `ı` | `ı` | `I` | `i` |
| U+0130 | `İ` | `i` | `İ` | `i` |
| U+0069 | `i` | `i` | `İ` | `i` |

Bu dört dışındaki **her** karakter için davranış = ilgili platformun Unicode
standart `lower()` / `upper()` / `casefold()` işlemi (bkz. §4).

### 2.3 `lower(s)`

1. `s = NFC(s)`
2. `İ` → `i`, `I` → `ı` uygula
3. kalan her harfe standart `lower()`
4. `U+0130` **çıktıda bulunmaz**

5. **Düzeltme (2026-12-05):** çıktıya son adım olarak yeniden `NFC` uygulanır
   (§2.7).

### 2.4 `upper(s)`

1. **Düzeltme (2026-12-05):** `s = lower(s)` (§2.3; NFC dahil). Önceden
   `s = NFC(s)` idi; `İ` + birleşen işaret (`İ̈`) gibi girdilerde P4
   (`upper(lower(x)) == upper(x)`) bozuluyordu. Artık P4 tanım gereği sağlanır.
   Tek karakterde yalnız iki çıktı değişti: `ẞ` → `SS`, `ϴ` → `Θ`.
2. `i` → `İ`, `ı` → `I` uygula
3. kalan her harfe standart `upper()`
4. çıktıya son adım olarak yeniden `NFC` uygulanır (§2.7)

### 2.5 `casefold(s)`

`casefold`, karşılaştırma anahtarıdır (hash, dedup, join). `fold()` ile
**aynı sonucu** vermek zorundadır — bu, spec 02 §3'te tanımlıdır.

1. `s = NFC(s)` → `lower(s)` (§2.3) → `fold(s)`
2. Garanti: çıktı yalnızca ASCII'dir (`[ -~]` + `0..9` + Latin-1 kalıntısı yok).
   Belgesiz karakterler (emoji vb.) **silinmez**, olduğu gibi kalır —
   `casefold` bir *silme* işlemi değildir.

> **Tasarım kararı:** Standart `casefold("İ")` = `i` + U+0307 döndürür.
> Bizim `casefold` çıktısında U+0307 **bulunmaz** (özellik testi #2).

### 2.6 `title(s)`

Kelime sınırı kuralı:

```
başlangıç_durumu = BAŞLANGIÇ
her karakter c için:
  eğer c harf değilse:
      çıktı += c
      başlangıç_durumu = BAŞLANGIÇ
  değilse (c harf):
      eğer başlangıç_durumu == BAŞLANGIÇ:
          çıktı += upper1(c)        # tek karakteri büyüt
          başlangıç_durumu = DEVAM
      değilse:
          çıktı += c                # olduğu gibi
  eğer c kesme işareti ise: başlangıç_durumu = DEVAM     # kesmeden sonra büyütme
  eğer c rakam ise:           başlangıç_durumu = DEVAM
  (aksi hâlde, ayraç sonrası: BAŞLANGIÇ)
```

`upper1(c)`: `c` tek karakterdir; §2.4 tablosu uygulanır (`i`→`İ`, `ı`→`I`).

**Düzeltme (2026-12-05):** birleşen işaretler (genel kategori `M*`) olduğu gibi
yazılır ve `başlangıç_durumu`nu **değiştirmez**; önceki harfe aittir
(`x̣yz` → `X̣yz`, eskiden `X̣Yz`). Çıktıya son adım olarak `NFC` uygulanır (§2.7).

Kesme işareti kümesi: `'` U+0027, `’` U+2019, `ʼ` U+02BC, `‘` U+2018,
`´` U+00B4, `` ` `` U+0060. **`normalize()` bunları `'` yapar;** `title()`
bunu kendisi de yapar (çağıran `normalize()` çağırmamış olabilir).

Örnekler:

| Girdi | Çıktı |
|---|---|
| `ankara'nın kitapları` | `Ankara'nın Kitapları` |
| `ışık` | `Işık` |
| `ığdır` | `Iğdır` |
| `istanbul` | `İstanbul` |
| `t.c. kimlik` | `T.C. Kimlik` |
| `123abc` | `123abc` |
| `a-b c` | `A-B C` |
| `'' quoted''` | `'' Quoted''` |

### 2.7 Çıktı NFC'dir (2026-12-05)

`lower`, `upper` ve `title` U+0307'yi NFC'den **sonra** siler. NFC'nin
birleştiremediği bir U+0307 iki işaretin arasındaysa, silinmesi birleşebilir bir
çift bırakır: `ç` + U+0307 + U+0301 → `ç` + U+0301. İkinci çağrı bunu `ḉ`
yapıyordu; P1, P4 ve P5 bozuluyordu. Bu yüzden üç fonksiyon da sonuca son adım
olarak yeniden `NFC` uygular: `lower("ç\u0307\u0301") == "ḉ"`.

---

## 3. Girdi/çıktı sözleşmesi

- Girdi `str`/`string`/`String`; **`null`/boş string geçerli**: boş string → boş string
- Fonksiyonlar **asla girdiyi yerinde değiştirmez** (JS'te string zaten immutable)
- Uzunluk korunmaz: `İ`→`i` ve `İ`→`İ` uzunluk değiştirebilir (bkz. `casefold`)
- Onarım (mojibake) bu modülün işi **değildir**; çağıran önce
  `fix_mojibake()` çağırır

---

## 4. Platform davranışları ve sapmalar

| Platform | Standart `lower`/`upper` yeterli mi? | Not |
|---|---|---|
| Python | Hayır (`str.lower`) | U+0130 → `i`+U+0307 üretir |
| Go | Hayır (`strings.ToLower`) | Unicode 15.x; `unicode.ToLower` Türkçe'yi bilmez |
| JS | **Evet** (`toLocaleLowerCase('tr')`) | U+0130 → `i` (birleşik nokta yok) — yine de tablo uygulanır tutarlılık için |
| PHP | Hayır (`mb_strtolower`) | Türkçe kuralı yok (üçüncü parametre kodlamadır, dil değil); `strtolower` **ASCII-only** |
| Java | **Evet** (`toLowerCase(Locale.forLanguageTag("tr"))`) | `toLowerCase()` root locale → `i` üretir, **kullanma** |

**Kural:** Hiçbir port "platform zaten yapıyor" diye özel tabloyu atlamaz.
Tablo uygulanır, kalanı platforma bırakılır. Aksi hâlde portlar arasında
fark oluşur.

### 4.1 ICU ile karşılaştırma (test)

`case` modülünün çıktısı, `lower` ve `upper` için ICU'nin `tr` locale sonucuyla
**bayt bayt aynı olmalıdır**. Sapma bulunan kod noktası varsa vektöre `xfail`
olarak eklenir ve `spec/01-case.md` güncellenir.

---

## 5. Test vektörü sözleşmesi

`data/vectors/case.json`:

```json
{
  "spec": "1.0.0",
  "unicode": "16.0.0",
  "cases": [
    {"fn": "lower",  "in": "IŞIK İSTANBUL",  "out": "ışık istanbul"},
    {"fn": "lower",  "in": "I",              "out": "ı"},
    {"fn": "lower",  "in": "İ",              "out": "i"},
    {"fn": "upper",  "in": "ışık",           "out": "IŞIK"},
    {"fn": "upper",  "in": "i",              "out": "İ"},
    {"fn": "casefold","in": "İ",             "out": "i"},
    {"fn": "title",  "in": "ankara'nın kitapları", "out": "Ankara'nın Kitapları"},
    {"fn": "title",  "in": "ığdır",          "out": "Iğdır"}
  ]
}
```

`fn`, `in`, `out` **üç alan zorunlu**. `xfail: true` olan kayıtlar
uygulamayı kırmaz ama raporda listelenir.

### Zorunlu altın çiftler

```
İSTANBUL -> istanbul     (Python: "istanbul" de doğru, şanslı)
ISPARTA  -> ısparta      (Python: "isparta"  ✗ YANLIŞ — asıl tuzak)
ığdır    -> Iğdır        (title)
KIZ     -> kız           (lower; "kız" zaten küçük)
KİLİME   -> kilime
```

---

## 6. Özellik testleri

| # | Özellik |
|---|---|
| P1 | `lower(lower(x)) == lower(x)` |
| P2 | `upper(x)` çıktısında U+0307 **yok** |
| P3 | `casefold(casefold(x)) == casefold(x)` |
| P4 | `upper(lower(x)) == upper(x)` — **iki tarafta da trkit'in `upper`'ı** (her x için) |
| P5 | **Düzeltme (2026-10-15):** `title(title(x)) == title(x)` — `title` idempotenttir. (Orijinal hâli "`lower(title(x)) == title(lower(x))`" idi; bir tarafı küçük harf, diğeri başlık harf olduğu için **hiçbir zaman** eşit olamaz.) |
| P6 | **Düzeltme (2026-10-15):** `I`, `i`, `ı`, `İ` dışındaki ASCII karakterlerde `lower`/`upper` ile platform standart davranışı **birebir aynı**. (Orijinal hâli "`ASCII-only girdilerde` birebir aynı" idi; bu `I→ı` ve `i→İ` ile doğrudan çelişiyordu — aynı belgenin §5 zorunlu çiftleri `ISPARTA → ısparta` diyor.) |
| P7 | `lower("I") == "ı"` ve `upper("ı") == "I"` — asla değişmez |
