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
| `loc` | bulunma hâli `-DA` | `locative`, `bulunma` |
| `eq` | eşitlik hâli `-(y)lA` | `equative`, `esitlik` |
| `ins` | alet/araç hâli `-(y)lA` | `instrumental`, `arac` |
| `acc` | belirtme hâli `-(y)I` (`arabayı`, `evi`) | `accusative`, `belirtme` |
| `poss` | 3. tekil iyelik `-(s)I` (`arabası`); ünsüzle biten kökte `acc` ile aynı (`evi`) | `possessive`, `iyelik` |
| `plur` | çoğul `-lAr` | `plural`, `cogul`, `çoğul` |
| `dim` | iyelik + çoğul (`poss` sonrası `plur`) | — |

`eq` ve `ins` aynı çıktıyı verir; ikisi de tutulur (Vikipedi şablonları ikisini de
kullanır).

**Düzeltme (2026-12-31, 0.7.0):** `acc` eskiden `-(s)I` üretiyordu, yani ünlüyle
biten kökte belirtme hâli yerine iyelik veriyordu (`araba` → `arabası`). Artık
`arabayı` verir. Eski çıktı yeni `poss` türündedir; `iyelik` takma adı da ona
geçti. `dim` artık `poss` üzerinden tanımlıdır, çıktısı değişmez (tek istisna
`o` zamiri: `onular` → `osular`).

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
| `abl` | `-DAn` | `D` = t/d, `A` = a/e |
| `loc` | `-DA` | `abl` ile aynı, sonda `n` yok |
| `eq`/`ins` | `-(y)lA` | `A` = a/e, `y` = tampon |
| `acc` | `-(y)I` | `I` = ı/i/u/ü, `y` = tampon |
| `poss` | `-(s)I` | `I` = ı/i/u/ü, `s` = tampon |
| `dim` | `poss` + `plur` | önce poss, sonra plural; araya ayraç girmeden |

**Düzeltme (2026-12-05):** `dim`'in ilk adımı istisna tablosunu da kullanır.
Kelimenin `[words]` kaydında `poss` varsa o biçim alınır, yoksa kural çalışır.
Önceden yalnız kural çalışıyordu: `dim("su")` = `susular`, ama
`plur(poss("su"))` = `suyular` (P2 bozuk). Artık `dim("su")` = `suyular`.

---

## 4. Ünlü uyumu

`A` ve `I` kökün son ünlüsünden okunur:

| Son ünlü | `A` | `I` |
|---|---|---|
| `a`, `ı`, `â` | `a` | `ı` |
| `o`, `u`, `û` | `a` | `u` |
| `e`, `i`, `î` | `e` | `i` |
| `ö`, `ü` | `e` | `ü` |

- Hiç ünlü yoksa (ör. "trk", "mbl") **kelime değiştirilmez** ve hata verilmez.
- `İstanbul` → `u` → `İstanbul'un`; `Ankara` → `a` → `Ankara'nın`.
- Uyuma uymayan kökler (`saat`, `rol`, `kontrol`) veridedir.

---

## 5. Tampon ünsüzü (n / y / s)

Tampon, kök ünlüyle bitiyorsa girer; başka koşul yoktur.

| Ek | Tampon | Örnek |
|---|---|---|
| `gen` | `n` | baba→baba**n**ın, örgü→örgü**n**ün |
| `dat` | `y` | baba→baba**y**a, kedi→kedi**y**e |
| `acc` | `y` | baba→baba**y**ı, araba→araba**y**ı |
| `poss` | `s` | baba→baba**s**ı, araba→araba**s**ı |
| `eq`/`ins` | `y` | araba→araba**y**la, 6→6'**y**la |
| `plur`/`abl`/`loc` | yok | babalar, babadan, babada |

**Düzeltme (2026-12-26):** `ö`/`ü` ile biten köklerde tamponu atlayan "yutulma"
kuralı kaldırıldı. `örgü` → `örgüün`, `tütsü` → `tütsüe` üretiyordu; `göz` ve
`süt` ünsüzle bittiği için kurala zaten ihtiyaç duymuyordu.

---

## 6. Ünsüz yumuşaması

Kök ünsüzle bitiyorsa ve ek **ünle** başlıyorsa (`gen`, `dat`, `acc`, `poss`) kökün son
ünsüzü yumuşar:

| Kökün sonu | Yumuşama | Örnek |
|---|---|---|
| `p` | `b` | kitap→kita**b**ı, kitaba |
| `ç` | `c` | ağaç→ağa**c**ı, ağacın |
| `k` | `ğ` | ekmek→ekme**ğ**i, ekmeğe |
| `nk` | `ng` | çelenk→çelen**g**i, kepenge |
| `t` | — | uygulanmaz (fiil köklerinde görülür: git→gider) |
| `c` | — | uygulanmaz (fiil köklerinde görülür: aç→açar) |

Ek ünsüzle başlıyorsa (`plur`, `abl`, `loc`, `eq`, `ins`) yumuşama olmaz:
`kitaplar`, `kitaptan`, `kitapla`.

### 6.1 Yumuşamayan kökler

- **Tek heceli kökler** (kökte tek ünlü): `ok`→`oku`, `top`→`topu`, `üç`→`üçün`,
  `kırk`→`kırkın`. Yumuşayanlar (`uç`→`ucu`, `renk`→`rengi`, `kap`→`kabı`)
  `[words]` içindedir.
- **Büyük harfle başlayan kökler**: özel adın yazımı ek alırken değişmez:
  `Zonguldak'ın`, `Kerkük'e`.
- **Sayı ve kısaltma okunuşları**.
- `[softening_exempt]` içindekiler: `hukuk`→`hukuku`, `ahlak`→`ahlakı`.

> **Kural:** kural motoru ne üretirse üretsin, **istisna verisi kazanır**.

---

## 7. `-DAn` / `-DA` için ünsüz benzeşmesi

| Kökün son ünsüzü | Ek başlangıcı | Örnek |
|---|---|---|
| `f s t k ç ş h p` (sert) | `t` | kitap→kita**p**tan, ağaç→ağaçtan |
| diğer ünsüzler (`b c d g ğ l m n r v z j`) | `d` | ev→ev**d**en, okul→okul**d**a |
| kök ünlüyle bitiyorsa | `d` | göz→göz**d**en, su→su**d**an |

Son ünsüz ünlü-benzeri (`y`) ise `d`: köy→köy**d**en.

---

## 8. Kesme işareti

| Kök | Kesme | Örnek |
|---|---|---|
| küçük harfle başlıyor | **yok** | kitabı, babanın, evden |
| büyük harfle başlıyor | **var** | Ankara'dan, İstanbul'un, Ankara'yla |
| büyük harfle başlıyor, `plur` | **yok** | Türkler, Ahmetler |
| sayı | **var** | 6'ya, 10'a, 1980'ler |
| kısaltma | **var** | NATO'ya, TBMM'ye, NATO'lar |
| ek boş (`nom`) | **yok** | 6, TBMM |

`opts.apostrophe=false` ile kesme bastırılabilir (URL/etiket üretiminde).

### 8.1 Büyük/küçük harf

Kelimenin ilk harfinden sonra da büyük harf varsa (`McDonald`, `İSTANBUL`)
kök yazıldığı gibi kalır, `[words]` tablosuna bakılmaz ve ek küçük harfle gelir:
`McDonald'ın`, `İSTANBUL'un`, `TÜİK'ten`. Bu köklerde `plur` da kesme alır:
`TÜİK'ler`. Diğer kelimelerde yalnız ilk harfin büyüklüğü geri konur.

---

## 9. Sayılar

Sayı kökü **okunuşuna** göre eklenir:

```
altı   → 6'ya        on    → 10'a        yüz  → 100'e
beş    → 45'e (son sözcük: "kırk beş")     bin  → 1000'de
```

- `0..999999999` desteklenir; `numwords()` aynı okunuşu döner
- Yazı girdisi `[+-]?[0-9]+([.,][0-9]+)*` biçimindedir; başka girdi hatadır
- Üçlü gruplar arasındaki nokta binlik ayracıdır: `1.000` → "bin" → `1.000'e`,
  `1.234,5` → "bin iki yüz otuz dört" → `1.234,5'ün`
- Ondalık varsa **tam kısım** okunur (`45,5` → "kırk beş" → `45,5'e`)
- Sayının yazımı değişmez (`3.14'ü`); işaret korunur (`-5'e`)
- Sonda nokta/virgül varsa (`6.`) eklenmez, korunur

---

## 10. Kısaltmalar ve akronimler

NFC uygulanıp harf olmayan karakterler atıldıktan sonra **tümüyle büyük ASCII harflerden** ve
en az 2 harften oluşan sözcük akronim sayılır ve son **harfin adıyla** okunur
(`letters.toml`, TDK harf adları). `KİTAP` ve `TÜİK` ASCII dışı harf içerdiği
için akronim değildir; kelime gibi okunur (§8.1).

```
NATO → tabloda "nato" → NATO'ya
TBMM → son harf "me"  → TBMM'ye
TDK  → son harf "ke"  → TDK'den
IBM  → tabloda "ay bi em" → IBM'e
```

`abbreviations.toml`'da **tanımlıysa** o okunuş kullanılır; tanımda
`suffix` alanı varsa ek doğrudan o verilir:

```toml
[abbr]
"TC"  = { reading = "te ce", suffix = "ye" }   # T.C.'ye
"Dr"  = { reading = "doktor" }
```

Akronime ek geldiğinde kesme işareti **daima** kullanılır.

---

## 11. İstisna önceliği

```
1. data/exceptions.toml  ->  [repair]  (bozuk girdi)
2. data/exceptions.toml  ->  [words][kok][ek]        -> doğrudan döner (birebir anahtar, fold yok)
3. kural motoru (şu belge)
   └─ sırasıyla: uyum -> tampon -> yumuşama -> ek birleştirme -> kesme
4. kelime boşa düştüyse [words] kaydı (yoksa girdi aynen döner)
```

Kurallar koda, sapmalar veriye gider. `docs/spec/05-data.md` §3.1'e bak.

---

## 12. Algoritma (sözde kod)

```
suffix(word, kind, opts) -> string
  1. word := repair(trim(word)); boşsa ""
  2. base := lower_TR(word)
  3. base ^[+-]?[0-9]+([.,][0-9]+)* ile başlıyorsa : number_path
  4. word kısaltma tablosunda veya akronimse       : acronym_path
  5. kind == poss ve base ünsüzle bitiyorsa        : kind := acc (ikisi aynıdır, tabloda tek biçim durur)
     inner_caps değilse ve words[base][kind] varsa : onu döndür
  6. v := son ünlü(base); yoksa veya kind == nom ise base
     A, I := §4 tablosu; ends := base ünlüyle bitiyor
     proper := word büyük harfle başlıyor
     mark := "'" if opts.apostrophe and proper else ""
  7. switch kind:
       plur    : base + (inner_caps ve base'de "'" yoksa mark) + "l" + A + "r"
                 (double_final kaydı varsa o)
       eq, ins : base + mark + (ends ? "y" : "") + "l" + A
       abl     : base + mark + D + A + "n"
       loc     : base + mark + D + A
       gen     : stem + mark + (ends ? "n" : "") + I + "n"
       dat     : stem + mark + (ends ? "y" : "") + A
       acc     : stem + mark + (ends ? "y" : "") + I
       poss    : stem + mark + (ends ? "s" : "") + I
       dim     : plur(poss)
     stem := soften(base); proper, okunuş, tek hece ve softening_exempt hariç
  8. büyük/küçük harfi geri koy (§8.1)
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
çelenk+acc = çelengi       üç+gen    = üçün        örgü+gen  = örgünün
araba+ins  = arabayla      Zonguldak+gen = Zonguldak'ın
araba+acc  = arabayı       araba+poss = arabası    su+poss   = suyu
Ahmet+plur = Ahmetler      TÜİK+abl  = TÜİK'ten    1923+gen  = 1923'ün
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
| P1 | `suffix(w, "nom") == w` |
| P2 | `suffix(suffix(w,"poss"), "plur") == suffix(w, "dim")` |
| P3 | Ek sonrası `fold` değişmez: `fold(w) == fold(suffix(w,k))` |
| P4 | Çıktı asla boş değil (girdi boş değilse) |
| P5 | Küçük harfli kökte kesme işareti yoktur |
| P6 | `suffix("İstanbul","gen") == "İstanbul'un"` (asla "İstanbul'ün") |
| P7 | `suffix("x","acc")` geçersiz ek → her dilde hata fırlatır |
| P8 | `suffix(w,k)` deterministiktir |
