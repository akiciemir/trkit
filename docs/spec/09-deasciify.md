# Spec 09 — `deasciify`

> Normatif. **SPEC_VERSION 1.0.0**

---

## 1. İmza

```
deasciify(s) -> str      deasciify("Opusmegi cagristiran") == "Öpüşmeği çağrıştıran"
```

ASCII klavyeyle yazılmış Türkçe metindeki `c g i o s u` / `C G I O S U`
harflerini gerektiğinde `ç ğ ı ö ş ü` / `Ç Ğ İ Ö Ş Ü` yapar. Diğer hiçbir
karakter değişmez; girdide zaten bulunan Türkçe harflere **dokunulmaz**.
Uzunluk (kod noktası) korunur.

## 2. Veri

`data/json/deasciify.json` — Deniz Yüret'in `turkish.el` karar listelerinden
`tools/gen_deasciify.py` ile üretilir (MIT, `data/LICENSE-deasciify.txt`).

```
{"schema":1, "context_size":10, "patterns": {"c": {"desen": sıra, ...}, "g": ..., "u": ...}}
```

`|sıra|` listedeki konumdur (küçük olan önce gelir), işaret sınıftır
(pozitif: hedef harf Türkçe olur).

## 3. Algoritma

Metin soldan sağa, kod noktası kod noktası işlenir; sol bağlam o ana kadar
düzeltilmiş metinden okunur.

```
için her i, c = s[i] ∈ {c g i o s u C G I O S U}:
    ctx = bağlam(i)
    m   = eşleşir(patterns[küçük(c)], ctx)
    c == "I" ise m yanlışken, diğerlerinde m doğruyken -> s[i] = türkçe(c)
```

**bağlam(i)** (`size = 10`): `2*size+1` boşluktan oluşan dizi, ortada `X`.

- Sağ: `i+1`'den başlayıp her harfi **küçük ASCII** karşılığıyla (`ç`→`c`,
  `İ`→`i`, `A`→`a`) yazar; harf olmayan ilk karakterde bir boşluk bırakıp durur.
  Dizi bu konumda kesilir.
- Sol: `i-1`'den geriye, düzeltilmiş metinden. ASCII harfler küçük, Türkçe
  harfler **büyük ASCII** (`ç`→`C`, `ı`→`I`, `İ`→`i`) yazılır; ardışık
  harf-dışı karakterler tek boşluk olur; sol yarı dolunca durur.
- Harf: yalnız ASCII `A–Z a–z` ve 12 Türkçe harf.

**eşleşir(liste, ctx)**: `rank = 2 * len(liste)`; her `start ∈ [0, size]` ve
`end ∈ [size+1, len(ctx)]` için `r = liste[ctx[start:end]]` varsa ve
`|r| < |rank|` ise `rank = r`. Sonuç `rank > 0`.

## 4. Doğruluk

`data/corpus/sample.tr.txt` Türkçe harfleri ASCII'ye çevrilip geri
dönüştürüldüğünde: aday harflerde **%97,5**, kelimelerde **%96,4** doğru.

## 5. Dürüst sınırlar

- İstatistiksel karar listesidir; özel adlar ve yabancı kelimeler bozulabilir
  (`Isparta` doğru kalır, nadir adlar `ı`/`ş` alabilir).
- Girdide zaten Türkçe harf varsa bunlar yalnız bağlam olarak kullanılır.
