# Spec 00 — Genel bakış

> trkit, Türkçe metinlerde her dilin ayrı ayrı ve çoğu kez **yanlış** yaptığı
> dört işi tek yerde, doğru yapar. Bu klasördeki belgeler **normatiftir**:
> bir uygulama bu kurallara uymak zorundadır.

**SPEC_VERSION 1.0.0 · Unicode 16.0.0 · lisans Apache-2.0**

---

## 1. Modüller

| Belge | Modül | Tek cümlelik görev |
|---|---|---|
| [01-case.md](01-case.md) | `case` | `I`↔`ı`, `İ`↔`i` ve kesme işaretine duyarlı title-case |
| [02-normalize.md](02-normalize.md) | `normalize` | temizlik, ASCII katlama, slug, mojibake onarımı |
| [03-suffix.md](03-suffix.md) | `suffix` | isim ekleri (çoğul, iyelik, hâl) |
| [04-search.md](04-search.md) | `search` | indeks/sorgu için aynı ön-işleme + motor preset'leri |
| [05-data.md](05-data.md) | `data` | istisna ve vektör dosyalarının biçimi |
| [06-conformance.md](06-conformance.md) | `conformance` | portların aynı sonucu vermesini doğrulama |
| [07-tokenize.md](07-tokenize.md) | `tokenize` | kelime/sayı/noktalama tokenleri, kod noktası konumları |
| [08-stem.md](08-stem.md) | `stem` | Snowball Turkish kök bulucu (libstemmer ile aynı) |
| [09-deasciify.md](09-deasciify.md) | `deasciify` | ASCII yazılmış metne Türkçe harfleri geri koyma |

---

## 2. Dil-bağımsız API

Yedi dilde **aynı isimler**, aynı sıra, aynı varsayılanlar:

```
lower(s)                  upper(s)                  title(s)
casefold(s)                                        -> alias: fold(s)

nfc(s)  nfd(s)  clean(s)  normalize(s, opts)
fold(s)  slug(s, opts)  fix_mojibake(s)

suffix(word, kind, opts)      numwords(n)
search_key(t)  stem_f5(t)  search_tokens(text)  meilisearch_preset()
tokenize(s)  stem(word)  deasciify(s)
sql_recipe(engine)            stopwords()
unicode_version()             spec_version()
```

| Kavram | Python | Go | JS | PHP | Java | Rust | C# | Ruby |
|---|---|---|---|---|---|---|---|---|
| fonksiyon | `tr.lower(s)` | `trkit.Lower(s)` | `trkit.lower(s)` | `TrKit\Text::lower($s)` | `TrKit.lower(s)` | `trkit::lower(s)` | `TrKit.Text.Lower(s)` | `TrKit.lower(s)` |
| opsiyonel | anahtar kelime | seçenek arayüzü | ikinci argüman | dizi | options kaydı | `_with` + options yapısı | `init` özellikli options record | anahtar kelime |
| hata | `ValueError` | `error` | `TypeError` | `InvalidArgumentException` | `IllegalArgumentException` | `Result<_, trkit::Error>` | `ArgumentException` | `ArgumentError` / `TypeError` |
| sürüm | `tr.__spec_version__` | `trkit.SpecVersion()` | `SPEC_VERSION` | `Text::specVersion()` | `TrKitSpec.VERSION` | `trkit::SPEC_VERSION` | `Text.SpecVersion()` | `TrKit.spec_version` |

---

## 3. Evrensel sözleşmeler

1. **Saf fonksiyonlar.** Girdi asla yerinde değiştirilmez; aynı girdi aynı çıktı.
2. **Boş string geçerli.** Her fonksiyon `""` için `""` döner (`slug` hariç —
   o da `""` döner), `null`/`None`/`nil` dışındaki tek geçersiz girdi yok.
3. **Geçersiz ek adı hata fırlatır**, sessizce yazım düzeltme yapılmaz.
   (Kabul edilen takma adlar §2'de listelidir.)
4. **Unicode 16.0.0.** Portların dil-içi Unicode sürümü farklı olabilir; bu
   yüzden spec yalnız Türkçe için gerekli kod noktalarını tanımlar ve
   `unicode_version()` her dilde sorgulanabilir.
5. **Karakter sayısı değil, kod noktası sayısı** esas alınır (Türkçe'de
   birleşik karakter nadir ama `casefold` üretebilir).
6. **Yeni davranış = önce vektör.** Bir kural değişecekse önce
   `data/vectors/*.json` güncellenir, sonra portlar uyarlanır. Aksi hâlde portlar
   birbirinden ayrılır.

---

## 4. Zemin: Python bunu neden yanlış yapıyor?

```python
>>> "I".lower()
'i'            # doğrusu: 'ı'
>>> "İ".lower()
'i̇'      # i + U+0307 birleşik nokta
>>> "ankara'nın".title()
"Ankara'Nın"  # kesme işaretinden sonrası da büyüdü
>>> "IŞIK".casefold()
'ışık'    # arama anahtarı ile sorgu anahtarı uyuşmuyor
```

```javascript
> "IŞIK İSTANBUL".toLocaleLowerCase('tr')   // doğru: "ışık istanbul"
> "I".toLowerCase()                          // "i"  ✗
> "ankara'nın".replace(/\b\w/g, ...)        // kesme işareti sorunu
```

```go
strings.ToLower("IŞIK")   // "işık"  ✗ (I→i, ı korunur)
strings.Title("ankara'nın kitapları") // "Ankara'Nın Kitapları" ✗
```

Aynı hata, beş dilde, farklı yerlerde tekrarlanıyor. `trkit` bunu bir kez,
doğru, test edilmiş ve belgelenmiş şekilde çözer.

---

## 5. Uyum politikası

| Durum | Politikası |
|---|---|
| Platform zaten doğru davranıyorsa (JS `toLocaleLowerCase('tr')`) | yine de tablo uygulanır (tutarlılık) |
| ICU ile fark | vektöre `xfail`, spec güncellenir |
| Yeni bir Türkçe sözcük hatası | `exceptions.toml` + vektör (kod değişmez) |
| Kuralların yetmediği durum | önce kural, gerekirse istisna — **istisnadır** |

---

## 6. Bu klasörü nasıl okumalı

1. `01-case.md` → 15 dakikada okunur, ilk modül bu olur.
2. `02-normalize.md` → slug'ın her yerde kullanıldığını gösterir.
3. `03-suffix.md` → uzun; özellikle §5 (yutulma) ve §6 (muafiyetler) kritik.
4. `06-conformance.md` → yeni port yazacaksan ilk okunan belge.
