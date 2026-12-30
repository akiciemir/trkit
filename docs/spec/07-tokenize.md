# Spec 07 — `tokenize`

> Normatif. **SPEC_VERSION 1.0.0 · Unicode 16.0.0**

---

## 1. İmza

```
tokenize(s) -> [(text, start, end, kind), ...]
```

- `start`/`end` **kod noktası** konumudur, `s[start:end] == text`. UTF-16
  (JS, Java) ve UTF-8 (Go, PHP) portları dönüştürmek zorundadır.
- `kind` ∈ `"word"`, `"number"`, `"punct"`.
- Girdi değiştirilmez (NFC, `clean` yok). Temiz çıktı isteyen `tokenize(clean(s))` yazar.

## 2. Karakter sınıfları

| Sınıf | Tanım |
|---|---|
| boşluk | platformun Unicode `White_Space`'i (Python `str.isspace`) |
| biçim | genel kategori `Cf` (ZWSP, ZWJ, U+00AD, yönlendirme işaretleri) |
| koşu | genel kategori `L*`, `M*`, `N*` veya `Cf` |
| harf | `L*` · rakam `Nd` |
| kesme | spec 01 `APOSTROPHES` kümesi |

## 3. Algoritma

```
i = 0
while i < len(s):
    c = s[i]
    boşluk veya biçim  -> i += 1, token yok
    koşu değil         -> (c, i, i+1, "punct"), i += 1
    aksi hâlde j = i+1 ve şu üçünden biri sürdükçe j += 1:
        s[j] koşu karakteri
        s[j] ∈ {".", ","} ve s[j-1], s[j+1] ikisi de Nd        (1.000,50)
        s[j] kesme ve s[j-1], s[j+1] ikisi de L/M/N            (İstanbul'da)
    sondaki biçim karakterleri tokene girmez (j geri çekilir)
    baş = text'in ilk kesme işaretine kadarki kısmı
    kind = baş harf içeriyorsa "word", yoksa "number"
```

## 4. Örnekler

| Girdi | Çıktı |
|---|---|
| `İstanbul'da 1.000,50 TL.` | `İstanbul'da`/word · `1.000,50`/number · `TL`/word · `.`/punct |
| `2026'da %50` | `2026'da`/number · `%`/punct · `50`/number |
| `H2O 5inci` | `H2O`/word · `5inci`/word |
| `kel` U+00AD `ime` U+200B ` son` | `kel­ime`/word (0–7) · `son`/word |
| `Dr. Ayşe` | `Dr`/word · `.`/punct · `Ayşe`/word |

## 5. Dürüst sınırlar

- Kısaltma noktası (`Dr.`), URL, e-posta ve tarih tek token değildir.
- `1,2,3` tek sayı tokenidir (Türkçe ondalık virgülü ile ayırt edilemez).
- Emoji ve semboller tek kod noktalı `punct` tokenleridir; ZWJ dizileri bölünür.
- Kategori tabloları platformun Unicode sürümünden gelir; vektörler yalnız
  Unicode 15.0'da da atanmış karakterleri kullanır.

## 6. Özellikler

| # | Özellik |
|---|---|
| P1 | her token için `s[start:end] == text` |
| P2 | tokenler örtüşmez ve sıralıdır |
| P3 | tokenlerin dışında kalan her karakter boşluk veya biçim karakteridir |
| P4 | `punct` tokenleri tek kod noktasıdır |
