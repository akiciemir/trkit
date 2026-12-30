# Spec 02 — `normalize`

> Normatif. **SPEC_VERSION 1.0.0 · Unicode 16.0.0**

---

## 1. Fonksiyonlar

| Fonksiyon | İş |
|---|---|
| `nfc(s)` / `nfd(s)` | yalnız Unicode normalizasyonu |
| `clean(s, opts?)` | görünmez karakter + işaret + boşluk temizliği |
| `fold(s)` | ASCII'ye katlama (Türkçe harfler dahil) |
| `slug(s, opts?)` | URL/ID güvenli anahtar |
| `fix_mojibake(s)` | UTF-8/Latin-1 karışımı onarımı |

---

## 2. `clean(s)`

### 2.1 Silinen karakterler

| Kategori | Kod noktaları |
|---|---|
| Sıfır genişlik | U+200B ZWSP, U+200C ZWNJ, U+200D ZWJ, U+FEFF BOM, U+2060 WORD JOINER |
| Yönlendirme (isteğe bağlı, `directions=false` default) | U+200E LRM, U+200F RLM, U+202A–U+202E, U+2066–U+2069 |
| Yapışkan işaret | U+00AD SOFT HYPHEN |

> **ZWNJ kararı (2026-10-15 düzeltmesi):** tablo U+200C'yi silinenler arasında
> sayar ve `opts.keep_zwnj=true` ile korunmasına izin verir — yani
> **varsayılan olarak silinir**. Metindeki eski "U+200C silinmez" cümlesi,
> seçeneğin varlık gerekçesiyle çelişiyordu ve kaldırıldı. ZWNJ'yi korumak
> isteyen çağıran `clean(s, keep_zwnj=True)` yazar.

### 2.2 Boşluk normalizasyonu

| Girdi | Çıktı |
|---|---|
| U+00A0 NBSP, U+2000–U+200A, U+202F, U+205F | U+0020 SPACE |
| U+0009 TAB, U+000A LF, U+000D CR, U+000B, U+000C | U+0020 SPACE |
| ardışık boşluklar (2+) | tek boşluk (`opts.collapse_spaces`, default true) |
| baştaki/sondaki boşluk | kırpılır (default true) |

### 2.3 İşaret normalizasyonu

| Girdi | Çıktı | Gerekçe |
|---|---|---|
| `’` U+2019, `ʼ` U+02BC, `‘` U+2018, `´` U+00B4, `` ` `` U+0060 | `'` U+0027 | kesme işareti tek tür olmalı |
| `“` U+201C, `”` U+201D | `"` | çift tırnak |
| `–` U+2013, `—` U+2014, `‒` U+2012, `−` U+2212 | `-` U+002D | tire/eksi |
| `­` U+00AD | sil | §2.1 |

### 2.4 Sıra

```
1. yönlendirme işaretlerini sil
2. yapışkan işaret + sıfır genişlik sil
3. Unicode normalizasyonu (NFC, opts.form)
4. işaretleri birleştir (tırnak, tire, kesme)
5. tüm boşluk benzerlerini SPACE yap
6. boşlukları birleştir / kırp
```

> **Sıra düzeltmesi (2026-12-01):** normalizasyon eskiden 1. adımdı. Silinen
> bir karakter birleşebilir bir çifti ayırıyorsa (`c` U+00AD U+0307) ilk geçiş
> `c` U+0307 bırakıyor, ikinci geçiş `ċ` yapıyordu; P1 bozuluyordu. NFC/NFKC
> silinen karakterlerin hiçbirini üretmez, bu yüzden silme önce gelir.

---

## 3. `fold(s)`

```
fold(s) = fold_map( lower( NFC( s ) ) )
```

`fold_map` tek geçişli bir karakter eşlemesidir:

| Küme | Hedef |
|---|---|
| `ç` `Ç` | `c` |
| `ğ` `Ğ` | `g` |
| `ı` `I` `İ` | `i` |
| `ö` `Ö` | `o` |
| `ş` `Ş` | `s` |
| `ü` `Ü` | `u` |
| `â` `Â` | `a` |
| `î` `Î` | `i` |
| `û` `Û` | `u` |
| `é` `É` `è` `È` | `e` |
| `ñ` | `n` |

Diğer Aksanlı Avrupa harfleri (à, ù, â, ê, ô …) varsayılan olarak **dokunulmaz**
(opts.fold_diacritics=true ile `a,u,e,o,c` vb. karşılıklarına indirgenir).

**Dokunulmayanlar:** rakamlar, ASCII noktalama, emoji, CJK, boşluk, satır sonu.
Türkçe'ye özgü olmayan katlama yapılmaz.

**Düzeltme (2026-12-05):** tek geçiş `fold(fold(x)) == fold(x)`'i garanti
etmiyordu. Katlanan harften sonra gelen işaret yeniden birleşebilir:
`û` + U+0301 → `u` + U+0301 → NFC `ú`; `ö` + U+0308 → `o` + U+0308 → NFC `ö`
(çıktıda Türkçe harf kalıyordu). Artık bir geçiş `NFC(fold_map(s))`'tir ve
sonuç değişmeyene kadar tekrarlanır. Değişen her geçiş en az bir birleştirme
yapar, yani döngü biter: `fold("kö\u0308") == "ko"`, `fold("kû\u0301") == "kú"`.

### 3.1 `casefold` ≡ `fold`

`casefold(x) == fold(x)` **zorunludur**. İki isim de dışa açılır (karşılaştırma
kullanıcıları için `casefold`, arama için `fold`).

---

## 4. `slug(s, opts)`

Varsayılan:

```
slug(s) = ayraç_ekle( fold( lower( NFC( clean(s) ) ) ) )
```

Adımlar:

1. `clean(s)` → normalize/fold uygulanmış temiz metin
2. **Kesme işareti (U+0027) silinir** — Türkçe ek ayracıdır, kelime bölmez.
   (2026-10-15: aşağıdaki örnek tablosu böyle davranıyordu; "her karakter →
   sep" kuralıyla çelişiyordu. Örnek kazanır.) `opts.keep` içinde `'` varsa
   korunur.
3. **Korunan karakterler:** `a-z 0-9` (ASCII'ye katlanmış). `opts.keep` ile
   `-`, `_`, `.` de korunabilir.
4. Diğer her karakter → `opts.sep` (varsayılan `-`)
5. Art arda gelen ayraçlar tekilleştirilir
6. Sondaki ayraç kırpılır
7. `opts.max_len` (varsayılan: yok) → son ayraçtan kes (`slug` kelime bölmez:
   yalnız `max_len` **açıkça** istenirse kesilir)
8. `opts.min_len` (varsayılan 1) → bundan kısa sonuç `""`

Örnekler:

| Girdi | Çıktı |
|---|---|
| `Çığlık Şöleni 2026!` | `ciglik-soleni-2026` |
| `IŞIK İSTANBUL` | `isik-istanbul` |
| `  Türkçe   metin  ` | `turkce-metin` |
| `İstanbul'da yağmur` | `istanbulda-yagmur` |
| `---` | `` (boş) |
| `ŞÖLENİ` | `soleni` |

**Türkçe garantisi:** slug çıktısında `ç ğ ı ö ş ü â î û` **bulunmaz**.

---

## 5. `fix_mojibake(s)`

### 5.1 Problem

UTF-8 metni Latin-1/CP1252/CP1254 ile okunduğunda `ş` → `Åž`, `ç` → `Ã§`,
`ı` → `Ä±`, `ü` → `Ã¼` olur. Bu bozulma **çift kodlamadır**.

### 5.2 Algoritma

```
fix_mojibake(s):
  sonuç = s
  tekrarla:                              # kodlama birden çok kez uygulanmış olabilir
      yeni = ""
      her "latin-1 ile kodlanabilir" karakter dizisi (segment) için:
          en iyi = segment
          her kodlama K in {latin-1, cp1252, cp1254, iso-8859-9}:
              dene = segment.encode(K).decode("utf-8")     # hata -> atla
              eğer skoor(dene) < skor(en iyi): en iyi = dene
          yeni += en iyi
      yeni += kodlanamayan karakterler (olduğu gibi)
      sonuç = yeni
      sonuç değişmediyse: dur
  döndür sonuç
```

`skoor(s)`: UTF-8 **ön ek baytı** olarak Latin-1'de görünen karakterlerin sayısı:

```
skor = sayı( c ∈ "ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö" ) + sayı( c ∈ U+0080..U+009F )
```

Kabul kuralı: yalnız `skor` **azalırsa** değişiklik kabul edilir. Bu, "Ärger"
(Almanca, `skor=1`, geri çözülemez) ile "Ä±" (mojibake, `skor=1 → 0`) ayrımını
doğru kurar: `Ärger` zaten geçerli UTF-8 üretmez, `Ä±` üretir.

> **Düzeltme (2026-10-15):** kümedeki `ç` **çıkarıldı**. `ç` Türkçenin temel
> harfidir; `skor("Ã§") = 1` olduğu halde `skor("ç") = 1` çıkıyordu, yani
> "yalnız skor azalırsa" kuralı en sık görülen onarımı (`Ã§` → `ç`) reddediyordu.
> Kalan küme aynen korunur; her port aynı kümeyi kullanmalıdır.

### 5.3 Segmentasyon

Bir karakter şu kodlamalardan biriyle kodlanabiliyorsa "segment"e dahildir:
`latin-1` → `cp1252` → `cp1254` → `iso-8859-9`. Kodlanamayan karakter segmenti
keser ve olduğu gibi korunur (emoji, CJK, Nadir Türkçe dışı).

### 5.4 Örnekler

| Girdi | Çıktı |
|---|---|
| `Ä±` | `ı` |
| `Ã§` | `ç` |
| `Ã¼` | `ü` |
| `Åž` | `Ş` |
| `Ã§iÃ§lÃ¼k` | `çiçlük` |
| `Ä±Ã§` | `ıç` |
| `Ärger` | `Ärger` (değişmez) |
| `naïve` | `naïve` (değişmez) |
| `Türkçe İstanbul 2026` | değişmez |

> **Düzeltme notu:** yukarıdaki iki satır eski hâlinde hatalıydı. UTF-8
> olarak `şişlük` değil, `Ã§` gerçekte U+00E7'dir (`ç` = U+00E7); UTF-8 `şişlük`
> = `ÅžiÅžlÃ¼k`'dir. Aynı şekilde `Ä±Ã§` → `ıç` verir.

### 5.5 Garanti

- `fix_mojibake` **idempotenttır**: `f(f(x)) == f(x)`. Değişen her tur skoru
  düşürür, bu yüzden döngü sonludur.
  **Düzeltme (2026-12-30):** eskiden en fazla iki tur dönüyordu; üç kez kodlanmış
  metin ikinci çağrıda yeniden değişiyordu.
- Zararsız: hiçbir segment bulunamazsa girdi bayt bayt aynı döner
- **Bilinen sınır:** karışık kodlama onarılmaz (örn. `ÅžiÅžlÃ¼k` = cp1252 `Şş`
  + latin-1 `ü`); §5.2 bir segment için tek kodlama dener. Vektörde
  `xfail: true` olarak işaretlenmiştir (`data/vectors/mojibake.json`).
- `normalize(s, mojibake=True)` bunu `clean()` öncesi çalıştırır;
  varsayılan `mojibake=False` (sürpriz yapmaz)

---

## 6. `normalize(s, opts)`

Herkese açık üst seviye birleştirici:

```
normalize(s, *, form="NFC", mojibake=False, collapse_spaces=True,
          trim=True, fold=False, strip_diacritics=False)
```

| `opts` | Etki |
|---|---|
| `form` | `"NFC"` \| `"NFD"` \| `"NFKC"` \| `"NFKD"` \| `None` |
| `mojibake` | `fix_mojibake` çalıştır (varsayılan **hayır**) |
| `fold` | sonuç `fold()` uygulanmış olur |
| `strip_diacritics` | aksanları da indirger |

> **Uyarı:** `NFKC` Türkçe'de "ﬁ" → "fi" gibi dönüşümler yapar ve `Å` → `A`
> gibi mojibake'yi sessizce gizleyebilir. Varsayılan **NFC**'dir.

---

## 7. Test vektörleri ve özellikler

`normalize.json`, `slug.json`, `mojibake.json` ayrı dosyalardır.
`fn` değerleri: `nfc nfd clean fold slug fix_mojibake normalize`.

| # | Özellik |
|---|---|
| P1 | `clean(clean(x)) == clean(x)` |
| P2 | `fold(fold(x)) == fold(x)` |
| P3 | `slug(slug(x)) == slug(x)` (aynı opts) |
| P4 | `slug(x)` içinde `[çğıöşüâîû]` yok |
| P5 | `fix_mojibake(fix_mojibake(x)) == fix_mojibake(x)` |
| P6 | `fix_mojibake` **her zaman** `x`'e eşit veya `x`'in düzeltilmiş hâli |
| P7 | ASCII girdide `clean` yalnız tanımlı dönüşümleri yapar (beyaz kutu) |
