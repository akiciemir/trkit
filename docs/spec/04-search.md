# Spec 04 — `search`

> Normatif. **SPEC_VERSION 1.0.0**

---

## 1. Temel kural — indeks ve sorgu **aynı** fonksiyonu kullanır

Bu, modülün tek kritik kuralıdır. Arama motorlarında Türkçe'nin en sık
başarısızlığı: indeks tarafı `lower()` ile, sorgu tarafı `fold()` ile
normalize edilir → `ışık` hiçbir zaman `isik` ile eşleşmez.

```
index_doc:  search_key(token)  ->  *folded* alan (gösterim için orijinal saklanır)
query:      search_key(token)  ->  aynı fonksiyon, aynı girdi
```

### 1.1 Depolama şeması

| Alan | İçerik |
|---|---|
| `title` / `*_display` | orijinal metin, **dokunulmaz** (kullanıcıya bu gösterilir) |
| `*_folded` | `search_key(token)` — arama/birleştirme alanı |
| `*_stem` | `stem_f5(search_key(token))` — opsiyonel, ön-eşleme hızlandırıcı |

Motor sorgusu **yalnızca** `*_folded` üzerinde yapılır.

---

## 2. `search_key(token)`

```
search_key(t) = fold( lower( NFC( t ) ) )
```

`fold` zaten `lower` uygular (spec 02 §3); burada ayrıca çağırmak **zararsız**
ve kasıtlıdır (okunabilirlik + `fold` uygulamasına güvenerek).

Çıktı örnekleri:

| Girdi | `search_key` |
|---|---|
| `IŞIK` | `isik` |
| `ışık` | `isik` |
| `İSTANBUL'da` | `istanbul'da` |
| `Ğüneş` | `gunes` |
| `ÇİĞLIK` | `ciglik` |

---

## 3. `stem_f5(token)`

Türkçe IR'de bilinen güçlü ve **bedava** baseline: ilk 5 harfe kırpma.

```
stem_f5(t):
  t = search_key(t)
  eğer len(t) <= 5: return t
  return t[:5]
```

Örnekler: `kitaplar→kitap`, `kitabımızdan→kitab`, `IŞIK→isik`,
`evden→evden` (5), `evde→evde`.

**Bilinen sınırlama (README'de belgelenir):** `ulaşmak/ulaşım/ulaştır` gibi
havuz sütunu birleşmeleri F5 ile yakalanmaz. Bu yüzden `stem_f5` **opsiyonel**
bir alan; asıl eşleşme `search_key` üzerinden yapılır.

### 3.1 Alternatifler (kapsam dışı, ileride)

| Yöntem | Durum |
|---|---|
| Snowball Turkish stemmer | v0.5+ (`stem()`), libstemmer uyumlu çıktı |
| Zeyrek lemma | **isteğe bağlı bağımlılık**, `analyze()` — varsayılan değil |

---

## 4. `search_tokens(text)`

```
search_tokens(text) -> [(display, key, stem), ...]
```

- Bölme (tokenizasyon): `fold` sonrası `[a-z0-9]+` + kesme işareti ayrı tutulur
  (`İstanbul'da` → `("İstanbul'da", "istanbul'da", "istan")`) — çünkü kesme
  işaretinin iki tarafı ayrı sorgulanabilir olmalı
- Rakamlar token olarak kalır (`2026` → `("2026","2026","2026")`)
- Boş/tek karakterli tokenler atılır

---

## 5. `meilisearch_preset()`

Meilisearch yapılandırmasına doğrudan verilebilir bir sözlük döner:

```json
{
  "stopWords": ["acaba", "ama", ...],
  "synonyms": { "tv": ["televizyon"], "telefon": ["cep", "gsm"] },
  "typoTolerance": {
    "enabled": true,
    "minWordSizeForTypos": { "oneTypo": 5, "twoTypos": 9 },
    "disableOnWords": ["türkiye", "istanbul"]
  },
  "separatorToIndex": ["'", "-"],
  "prefixSearch": "last"
}
```

- `stopWords`: `data/stopwords.tr.toml` (~250 kelime, kaynak: TDK + Vikipedi
  sıklık listesi; **kopyalanmadan** kendi listemiz)
- `typoTolerance` eşikleri Türkçe için yükseltilir: 4 harfli kelimede 1 yazım
  hatası çok yanlış sonuç verir → `oneTypo: 5`
- `synonyms`: kullanıcı genişletebilir, `preset()` yalnız **başlangıç** verir

### 5.1 Sık kullanılan alanlar (kullanıcı eki)

`meilisearch_settings(index, *, searchable=[...], displayed=[...],
filterable=[...])` → dizine göre alan önerisi döner.

---

## 6. SQL tarifleri

### 6.1 SQLite FTS5

```sql
CREATE VIRTUAL TABLE docs_fts USING fts5(
  body_folded,       -- search_key() ile doldurulur
  content='',         -- orijinal gösterim ayrı tabloda
  tokenize = "unicode61 remove_diacritics 2"
);
```

**Tuzak:** `unicode61` **Türkçe için ı/İ'yi doğru katlamaz**
(`remove_diacritics 2` bile `ı`→`i` yapmaz). Bu yüzden:

| Sorun | Çözüm |
|---|---|
| `IŞIK` ≠ `isik` | `body_folded` sütununa `search_key()` yaz |
| Aksanlı karakterlerde hatalı eşleşme | `remove_diacritics 2` yerine elle katlama tercih edilebilir |
| Arama yaparken katlama gerekiyor | `docs_fts MATCH 'isik*'` — sorgu da `search_key()`'ten geçer |

Alternatif (kısa metinlerde): `tokenize='trigram'` — katlama gerektirmez ama
sözcük sınırı kaybolur.

### 6.2 MariaDB / MySQL

| Sürüm | Öneri |
|---|---|
| MySQL 8.0+ | `utf8mb4_0900_ai_ci` (Unicode 9.0, Türkçe harfler doğru) |
| MariaDB 10.6+ | `utf8mb4_turkish_ci` |
| Eski | `utf8mb4_general_ci` → **Türkçe için yanlış**, kullanma |

```sql
ALTER TABLE docs
  ADD COLUMN title_folded VARCHAR(255)
    CHARACTER SET utf8mb4 COLLATE utf8mb4_turkish_ci
    GENERATED ALWAYS AS (title) STORED;
```

> **Tuzak (README'ye yazılacak):** MariaDB'nin `utf8mb4_turkish_ci`
> collation'ı `I`/`ı` ve `İ`/`i` karşılaştırmasını **doğru** yapar; ama
> `ş`/`s`, `ğ`/`g` **katlamaz**. Katlama gerekiyorsa ayrı `*_folded` sütunu
> şarttır — collation tek başına yetmez.

### 6.3 PostgreSQL

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;
-- unaccent Turkish için yeterli değil (ı → i üretmez), yine folded sütun şart
CREATE INDEX docs_key_idx ON docs USING gin (to_tsvector('simple', title_folded));
-- fuzzy: pg_trgm üzerinde similarity(title_folded, 'isik')
```

---

## 7. Test vektörleri ve özellikler

`search.json`: `fn` ∈ `search_key`, `stem_f5`, `search_tokens`, `meilisearch_preset`.

| # | Özellik |
|---|---|
| P1 | `search_key` idempotent |
| P2 | `search_key(x)` içinde `[çğıöşüâîû]` yok |
| P3 | `search_key(search_key(x)) == search_key(x)` |
| P4 | `stem_f5(stem_f5(x)) == stem_f5(x)` |
| P5 | `search_key("IŞIK") == search_key("ışık") == "isik"` (P6'nın kalbi) |
| P6 | `meilisearch_preset()` her çağrıda aynı sözlüğü döner (deterministik) |
| P7 | `stem_f5(x)` uzunluğu `<= max(5, len(search_key(x)))` |
