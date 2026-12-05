# Spec 03 — `suffix`

> Normatif. En özgün ve en zor modül. **SPEC_VERSION 1.0.0**
> Kapsam: **yalnız isim ekleri** — çoğul, iyelik ve hâl. Fiil çekimi yok.

---

## 1. Kapsam ve terimler

| Terim | Anlam |
|---|---|
| kök | ek eklenmeden önceki biçim (ad, soyadı, kısaltma, sayı) |
| son ünlü | kökteki **son** Türkçe ünlü (uyum buradan okunur) |
| tampon | ünlüyle biten köke giren n/y/s ünsüzü |
| yumuşama | kökün son ünsüzünün değişmesi (kitap→kitabı) |
| benzeşme | ekinin ilk ünsüzünün köke uyumu (kitap→kitaptan) |

---

## 2. Ek türleri ve takma adlar

| Kanonik | Anlam | Takma adlar |
|---|---|---|
| `nom` | isim hâli (ek yok) | `nominal`, `isim` |
| `gen` | ilgi/aitlik hâli `-In` | `genitive`, `ilgi`, `genel` |
| `dat` | yönelme hâli `-A` | `dative`, `yönelme`, `hedef` |
| `abl` | ayrılma hâli `-DAn` | `ablative`, `ayrilma`, `çıkma` |
| `loc` | bulunma hâli `-DAm` | `locative`, `bulunma` |
| `eq` | eşitlik hâli `-lA` | `equative`, `esitlik` |
| `ins` | alet/araç hâli `-lA` | `instrumental`, `arac` |
| `acc` | belirtme hâli `-I` (3. tekil iyelik) | `accusative`, `belirtme`, `iyelik` |
| `plur` | çoğul `-lAr` | `plural`, `cogul`, `çoğul` |
| `dim` | belirtme + çoğul (`acc` sonrası `plur`) | — |

`eq` ve `ins` aynı çıktıyı verir; ikisi de tutulur (Vikipedi şablonları ikisini de
kullanır).

**Geçersiz ek adı:** her dilde hata — Python `ValueError`, Go `error`, JS `TypeError`,
PHP `InvalidArgumentException`, Java `IllegalArgumentException`.

---

## 3. Arkifonem şablonları

`|` = "veya", parantez = "isteğe bağlı tampon".

| Ek | Şablon | Uygulama |
|---|---|---|
| `nom` | — | kök aynen |
| `plur` | `-lAr` | `A` = a/e |
| `gen` | `-(n)In` | `I` = ı/i/u/ü (son ünlüye göre), `n` = tampon |
| `dat` | `-(y)A` | `A` = a/e, `y` = tampon |
| `abl` | `-DAn` | `D` = t/d, `A` = a/e, `n` = ekin sonu (harf değil) |
| `loc` | `-DAm` | aynı + `m` |
| `eq`/`ins` | `-lA` | doğrudan eklenir |
| `acc` | `-(s)I` | `I` = ı/i/u/ü, `s` = tampon |
| `dim` | `acc` + `plur` | önce acc, sonra plural; araya ayraç girmeden |

**Düzeltme (2026-12-05):** `dim`'in `acc` adımı istisna tablosunu da kullanır.
Kelimenin `[words]` kaydında `acc` varsa o biçim alınır, yoksa kural çalışır.
Önceden yalnız kural çalışıyordu: `dim("su")` = `susular`, ama
`plur(acc("su"))` = `suyular` (P2 bozuk). Artık `dim("su")` = `suyular`.

---

## 4. Ünlü uyumu

Son ünlü dört "hücreden" birine düşer:

| Son ünlü | Yön | `A` | `I` |
|---|---|---|---|
| `a`, `ı`, `o`, `u` | **düz** (arka) | `a` | `u` |
| `e`, `i`, `ö`, `ü` | **yuvarlak** (ön) | `e` | `ü` |

- Kökte Türkçe ünlü yoksa ASCII ünlülere bakılır; hiç ünlü yoksa
  (ör. "trk", "mbl") **kelime değiştirilmez** ve hata verilmez.
- Yuvarlaklık (ö/ü vs o/u) ek seçiminde **kullanılmaz**; yalnız sesli/düz
  ayrımı vardır. Bu, Türkçe'nin gerçek kuralıdır.

**Tuzak (en sık hata):** `İstanbul` son ünlüsü `u` → düz → `acc` = `u`:
`İstanbul'u` ✓ **doğrudur** (genitive `İstanbul'un` ile karıştırma). Ama `Ankara` son ünlüsü `a` → düz → `ı`:
`Ankara'nın` ✓. İkisini karıştırmak yaygın hatadır.

---

## 5. Tampon ünsüzü (n / y / s)

Tampon **yalnız kök ünlüyle bitiyorsa** ve ekin ilk sesli **ünlü** ise girer.

| Ek | Tampon | Örnek |
|---|---|---|
| `gen` | `n` | baba→baba**n**ın, kedi→kedi**n**in |
| `dat` | `y` | baba→baba**y**a, kedi→kedi**y**e, su→su**y**a |
| `acc` | `s` | baba→baba**s**ı, araba→araba**s**ı |
| `plur`/`abl`/`loc`/`eq` | yok | baba→babalar, babada, babayla |

### 5.1 Yutulma kuralı (absorb)

> **Kökün son ünlüsü `ö` veya `ü` ise tampon hiç girmez**; ek ünlüsü zaten
> kökün kendi ünlüsüdür (yuvarlak/yuvarlaksız karşılığı).

| Kök | Ek | Sonuç | Neden |
|---|---|---|---|
| `göz` | `gen` | `gözün` | ö→ü, tampon yok |
| `göz` | `dat` | `göze` | ö→e, tampon yok |
| `göz` | `acc` | `gözü` | ö→ü |
| `süt` | `dat` | `süte` | ü→e |
| `böyle` | `dat` | `böyleye` | son ünlü **e** → tampon **var** |
| `kedi` | `gen` | `kedinin` | son ünlü **i** → tampon **var** |

Bu tek satırlık kural, yüzlerce kelimeyi istisnaya düşürmeden kurtarır.

---

## 6. Ünsüz yumuşaması

Kök ünsüzle bitiyorsa ve ek **ünle** başlıyorsa (`gen`, `dat`, `acc`) kökün son
ünsüzü yumuşar:

| Kökün sonu | Yumuşama | Örnek |
|---|---|---|
| `p` | `b` | kitap→kita**b**ı, kitaba |
| `ç` | `c` | ağaç→ağa**c**ı, ağacın |
| `k` | `ğ` | ekmek→ekme**ğ**i, ekmeğe |
| `t` | — | uygulanmaz (fiil köklerinde görülür: git→gider) |
| `c` | — | uygulanmaz (fiil köklerinde görülür: aç→açar) |

Ek ünsüzle başlıyorsa (`plur`, `abl`, `loc`, `eq`) yumuşama olmaz:
`kitaplar`, `kitaptan`, `kitapla`.

### 6.1 Muafiyetler — istisna verisi

Tek heceli CVC köklerde yumuşama çoğu zaman yanlış olur. `softening_exempt`
ile kapatılır:

```
at  -> atı, atın      (adı yumuşaması olmaz)
ad  -> adı, adın
top -> topu, topun    (vuruş topu)
aç  -> açı            (kelime "açı" olurdu)
uç  -> ucu            (yumuşama olur — istisnadır, çünkü ç->c burada doğru)
```

> **Kural:** kural motoru ne üretirse üretsin, **istisna verisi kazanır**.

---

## 7. `-DAn` / `-DAm` için ünsüz benzeşmesi

| Kökün son ünsüzü | Ek başlangıcı | Örnek |
|---|---|---|
| `f s t k ç ş h p` (sert) | `t` | kitap→kita**p**tan, ağaç→ağaçtan |
| diğer ünsüzler (`b c d g ğ l m n r v z j`) | `d` | ev→ev**d**en, okul→okul**d**a |
| kök ünlüyle bitiyorsa | `d` | göz→göz**d**en, su→su**d**an |

Son ünsüz ünlü-benzeri (`y`) ise `d`: köy→köy**d**en.

---

## 8. Kesme işareti

| Kökün okunuşu | Kesme | Örnek |
|---|---|---|
| ünsüzle bitiyor | **yok** | kitabı, evden, kitaplar |
| ünlüyle bitiyor | **var** | Ankara'dan, baba'nın, arabası |
| sayı | **daima var** | 6'ya, 10'a, 45'e |
| kısaltma | **daima var** | NATO'ya, TBMM'ye, ABD'ye |

`opts.apostrophe=false` ile kesme bastırılabilir (URL/etiket üretiminde).

---

## 9. Sayılar

Sayı kökü **okunuşuna** göre eklenir:

```
altı   → 6'ya        on    → 10'a        yüz  → 100'e
beş    → 45'e (son sözcük: "kırk beş")     bin  → 1000'de
```

- `0..999999999` desteklenir; `numwords()` aynı okunuşu döner
- Ondalık varsa **tam kısım** okunur (`45,5` → "kırk beş" → `45,5'e`)
  ve dokümana yazılır
- Sonda nokta/virgül varsa (`6.`) eklenmez, korunur

---

## 10. Kısaltmalar ve akronimler

Bir sözcük (noktalar temizlenerek) **tümüyle büyük ASCII harflerden** ve en az
2 harften oluşuyorsa akronim sayılır ve **harf adlarıyla** okunur
(`letters.toml`):

```
NATO → n-ene-a-te-o → son sözcük "o"  → ünlü → back → "ya"  → NATO'ya
TBMM → tebe-emme-emme → son sözcük "emme" (ünlü) → "ye" → TBMM'ye
ABD  → a-be-de → "de" → front → "ABD'ye"
IBM  → i-be-em → "em" → "IBM'e"
```

`abbreviations.toml`'da **tanımlıysa** o okunuş kullanılır; tanımda
`suffix` alanı varsa ek doğrudan o verilir:

```toml
[abbr]
"TC"  = { reading = "tebe ce", suffix = "ye" }   # T.C.'ye
"Dr"  = { reading = "doktor" }
```

Akronimlerde kesme işareti **daima** kullanılır.

---

## 11. İstisna önceliği

```
1. data/exceptions.toml  ->  [repair]  (bozuk girdi)
2. data/exceptions.toml  ->  [words][kok][ek]        -> doğrudan döner
3. kural motoru (şu belge)
   └─ sırasıyla: uyum -> yutulma -> yumuşama -> ek birleştirme -> kesme
4. kelime boşa düştüyse [words] kaydı (yoksa girdi aynen döner)
```

Kurallar koda, sapmalar veriye gider. `docs/spec/05-data.md` §3.1'e bak.

---

## 12. Algoritma (sözde kod)

```
suffix(word, kind, opts) -> string
  1. word := trim(word)
  2. word := repair(word)                      # exceptions.toml
  3. word := lower_TR(word)                     # "KİTAP" -> "kitap"
  4. if word is empty: return ""
  5. if word matches ^[+-]?[0-9]+([.,][0-9]+)?$ : return number_path(word, kind)
  6. if word (letters only) is all A-Z and len>=2 : return acronym_path(word, kind)
  7. if word in words[word] and kind in words[word] : return words[word][kind]
  8. v := last_turkish_vowel(word)
     if v == NONE: return word                 # ünlüsüz sözcük: dokunma
  9. cell := BACK if v in {a,ı,o,u} else FRONT
     A := "a" if BACK else "e"
     I := "u" if BACK else "ü"
 10. base := word
     if word ends with a vowel and cell == FRONT and v in {ö,ü}:
         absorb := true
 11. switch kind:
       nom, dim0 : out := base
       plur : out := base + "l" + A + "r"
       eq, ins  : out := base + "l" + A
       gen : out := base + (absorb ? "" : "n") + I + "n"
       dat : out := base + (absorb ? "" : "y") + A
       abl : out := base + D(base) + A + "n"
       loc : out := base + D(base) + A + "m"
       acc : out := base + (absorb ? "" : "s") + I
 12. if kind in {gen, dat, acc}: out := soften(out_base) + ek
     (softening kök ünsüzle bitiyorsa; softening_exempt kontrolü ile)
 13. çift ünsüz (double_final) kontrolü -> plural
 14. kesme işareti: son ses ünlü ise (veya sayı/kısaltma ise) ekle
 15. no_buffer / kelime-bazlı istisna varsa o uygulanır
```

---

## 13. Vektör sözleşmesi

`data/vectors/suffix.json`:

```json
{
  "spec": "1.0.0",
  "cases": [
    {"fn": "suffix", "in": ["kitap",  "acc"],  "out": "kitabı"},
    {"fn": "suffix", "in": ["Ankara","abl"],  "out": "Ankara'dan"},
    {"fn": "suffix", "in": ["İstanbul","acc"], "out": "İstanbul'u"},
    {"fn": "suffix", "in": ["6", "dat"],       "out": "6'ya"},
    {"fn": "suffix", "in": ["NATO", "dat"],    "out": "NATO'ya"}
  ]
}
```

`in` her zaman `[kelime, ek]` çiftidir. `xfail: true` kayıtlar kuralın henüz
karşılanmadığını belirtir (raporda görünür, CI'yı kırmaz).

### Zorunlu altın çiftler

```
kitap+acc  = kitabı        ağaç+acc  = ağacı       ekmek+acc = ekmeği
kitap+gen  = kitabın       ağaç+gen  = ağacın      ekmek+gen = ekmeğin
kitap+dat  = kitaba        baba+dat  = babaya      kedi+dat  = kediye
kitap+abl  = kitaptan      ev+abl    = evden       top+acc   = topu
göz+gen    = gözün         göz+dat   = göze        süt+loc   = sütte
İstanbul+acc = İstanbul'u  Ankara+gen  = Ankara'nın
6+dat      = 6'ya          45+loc    = 45'te       100+abl   = 100'den
TBMM+dat   = TBMM'ye       NATO+dat  = NATO'ya     ABD+dat   = ABD'ye
```

---

## 14. Bilinen sınırlar (README'ye de yazılır)

Dürüst olmak gerekirse, bu motor **tam bir morfolojik çözümleyici değildir**:

1. **Çok heceli köklerde düşme olayı** (ünsüz düşmesi: `burun`+`da`=`burunda`,
   `saat`+`de`=`saatte`) kural olarak değil **veri** olarak modellenir.
   Türkçede bu olayın tamamı ünsüz öbeği + vurgu modeliyle açıklanır; bunu
   kural motoruna yazmak doğruluk artırmaz, kırılganlık artırır.
2. **Düzensiz çoğul** (`oğul`→`oğullar`) veri dosyasındadır.
3. **Bileşik sözcükler** (`gözlük`, `kitaplık`) isim eklerinin kökü içinde
   kaybolması nedeniyle kısmen bozulur (`gözlüğün` çalışır, `gözlük`+`acc`
   = `gözlüğü` ✓ çalışır; ama `kitaplık`+`abl`=`kitaplıktan` ✓ de çalışır).
   Sorun yalnız **gerçek morfolojik bozulma** yaşayan sözcüklerdedir.
4. **Sayı + ölçü** (`5 kg` → `5 kilonun`) desteklenmez; `suffix()` tek sözcük alır.
   Çok sözcüklü girdi verilirse **yalnız son sözcüğe** uygulanır.

Bu sınırlar bilinçlidir: kapsam şişerse proje biter. Bütün bunlar
`exceptions.toml`'a eklenerek kapatılabilir — katkıcı kodu bilmesine gerek yok.

---

## 15. Özellik testleri

| # | Özellik |
|---|---|
| P1 | `suffix(w, "nom") == w` (küçük harfe çevrilmiş) |
| P2 | `suffix(suffix(w,"acc"), "plur") == suffix(w, "dim")` |
| P3 | Ek sonrası `fold` değişmez: `fold(w) == fold(suffix(w,k))` |
| P4 | Çıktı asla boş değil (girdi boş değilse) |
| P5 | Çıktının son karakteri ünlü ise kesme işareti var |
| P6 | `suffix("İstanbul","gen") == "İstanbul'un"` (asla "İstanbul'ün") |
| P7 | `suffix("x","acc")` geçersiz ek → her dilde hata fırlatır |
| P8 | Çıktı girdi girdi kısaltmasına bağlı: `suffix(w,k)` deterministik |
