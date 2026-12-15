# Spec 08 — `stem`

> Normatif. **SPEC_VERSION 1.0.0 · Snowball 3.2.0**

---

## 1. İmza

```
stem(word) -> str
stem(word) == snowball_turkish( lower(word) )
```

- `lower` spec 01'deki Türkçe küçük harf dönüşümüdür (NFC dahil).
- `snowball_turkish`, Snowball 3.2.0 `algorithms/turkish.sbl` derlemesidir;
  çıktı libstemmer ile **aynıdır**. Boş girdi `""` döner.
- Tek kelime içindir; metin için `tokenize` sonrası her `word` tokenine uygulanır.

## 2. Kaynak ve lisans

- Her port, `tools/snowball/` altındaki üretilmiş kodu ve Snowball runtime'ını
  **kendi paketine gömer** (sıfır runtime bağımlılığı kuralı korunur).
- Lisans BSD-3-Clause; `tools/snowball/COPYING` her portta gömülü kodun yanında durur.
- Yeniden üretim: `SNOWBALL_DIR=... bash tools/snowball/gen.sh` (Snowball v3.2.0
  kaynağı + gcc).

## 3. Uygulama notları

- Üretilen sınıf durumunu örnekte tutar: her çağrıda yeni örnek ya da
  iş parçacığı başına bir örnek.
- Python runtime'ı `stemWord` içinde `_stem` çağırırken 3.2.0 üreticisi `stem`
  yazar; Python portu `set_current` / `stem` / `get_current` kullanır.
- Java üretimi `-p org.tartarus.snowball.SnowballStemmer` ister (`stem()` onu override eder).
- PHP üretimi tipli sınıf sabitleri yazar (PHP 8.3); PHP 8.1+ desteği için tipler silinir, mantık aynı kalır.

## 4. `stem_f5` ile farkı

`stem_f5` (spec 04) aramada kaba ön-eşleme için ilk 5 harftir. `stem` dilbilgisi
kurallı kök bulucudur, daha yavaştır ve indeks alanı olarak isteğe bağlıdır.

## 5. Vektörler

`data/vectors/stem.json`: `data/corpus/sample.tr.txt` içindeki tüm benzersiz
`word` tokenleri + birkaç sınır durumu (büyük harf, kesme işareti, boş girdi).
