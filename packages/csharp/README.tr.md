# trkit C# / .NET için

[English](https://github.com/akiciemir/trkit/blob/main/packages/csharp/README.md) | Türkçe

.NET 8+ için Türkçe metin hijyeni: Türkçeye uygun büyük/küçük harf, temizlik,
ASCII katlama, slug, mojibake onarımı, isim ekleri, sayı okunuşları, token'lar,
kökler ve arama anahtarları. trkit spec 1.0.0'ı uygular ve ortak uyumluluk
vektörlerinin hepsini geçer. Hiçbir bağımlılığı yoktur, yalnızca .NET
çalışma zamanını kullanır. Trimming ve Native AOT ile uyumludur.

NuGet paketi: `TrKit`. Namespace: `TrKit`.

```
dotnet add package TrKit
```

## Kullanım

```csharp
using TrKit;

Text.Lower("ISPARTA");                        // "ısparta"
Text.Upper("istanbul");                       // "İSTANBUL"
Text.Title("ankara'nın kitapları");           // "Ankara'nın Kitapları"
Text.Slug("Çığlık Şöleni 2026!");             // "ciglik-soleni-2026"
Text.Fold("IŞIK");                            // "isik"
Text.FixMojibake("Ã§alÄ±ÅŸma");              // "çalışma"
Text.Suffix("kitap", SuffixKind.Acc);         // "kitabı"
Text.Suffix("araba", SuffixKind.Acc);         // "arabayı"
Text.Suffix("araba", SuffixKind.Poss);        // "arabası"
Text.Suffix("Ankara", "ablative");            // "Ankara'dan" (takma adlar kabul edilir)
Text.Suffix("TBMM", "dat");                   // "TBMM'ye"
Text.Numwords(45);                            // "kırk beş"
Text.SearchKey("İstanbul'da");                // "istanbul'da"
Text.SearchTokens("2026 yılı İstanbul");      // [SearchToken { Display = 2026, Key = 2026, Stem = 2026 }, ...]
Text.Tokenize("İstanbul'da 1.000,50.");       // [Token { Text = İstanbul'da, Start = 0, End = 11, Kind = word }, ...]
Text.Stem("kitapları");                       // "kitap"
Text.Deasciify("Turkce karakterleri duzelt"); // "Türkçe karakterleri düzelt"
```

Seçenekler `init` özellikli record'lardır. Verilmeyen özellikler varsayılan değerini korur:

```csharp
Text.Slug("a b", new SlugOptions { Sep = "_", MaxLen = 40 });
Text.Clean(s, new CleanOptions { Directions = true });
Text.Normalize(s, new NormalizeOptions { Mojibake = true, Fold = true });
```

Her fonksiyon saftır, thread-safe'tir ve `""` için `""` döner. `null` girdi,
bilinmeyen ek türü (`SuffixKinds.Parse`) ya da geçersiz seçenek
`ArgumentException` fırlatır. Veri erişimcileri `Exceptions()`,
`Abbreviations()`, `Letters()`, `Stopwords()`, `LoadExceptions(overrides)` ve
`DataManifest()`'tir. Derlemeye gömülü JSON dosyalarını okurlar.

## Derleme, test, uyumluluk

```
cd packages/csharp
dotnet test tests                                    # birim ve özellik testleri
dotnet run --project conformance -- --data data      # [--module suffix] [--json] [--quiet]
dotnet pack src/TrKit -c Release
```

Uyumluluk aracının çıkış kodları spec 06'ya uyar: 0 her şeyin geçtiği ya da
xfail olduğu, 1 bir uyuşmazlık olduğu, 2 bir vektör ya da şema hatası olduğu
anlamına gelir. Testler case, normalize, suffix, numbers, search ve data
modüllerini kapsar. MANIFEST sha256 değerlerini de denetler ve spec
özelliklerini sabit tohumlu bir derlem üzerinde çalıştırır.

Veri kopyasını depo kökünden `python -X utf8 tools/sync_data.py csharp` ile
yenileyin.

## Bilinen sınırlar

- `UnicodeVersion()` çalışma zamanının karakter tablolarını bildirir: .NET 8'de
  15.0.0, .NET 9'da 15.1.0, .NET 10+'da 16.0.0. NFC/NFD `string.Normalize`
  (ICU) ile yapılır. Spec 16.0.0'ı hedefler ama hiçbir vektör bu farka bağlı
  değildir.
- Python'un `isdigit`'i `CharUnicodeInfo.GetDigitValue` ile okunur;
  `Case_Ignorable` (`Lower`'daki Yunanca son sigma) genel kategorilerden
  yaklaşık olarak çıkarılır. Bu yalnızca nadir, Türkçe olmayan karakterlerde
  fark eder.
- `Numwords(string)` yalnızca ASCII sayıları okur: isteğe bağlı işaret,
  rakamlar ve `.`/`,` grupları.
- `Stem`, Snowball 3.2.0 Türkçe kök bulucusunu ve çalışma zamanını iç sınıflar
  olarak gömer (BSD-3-Clause, paketteki `LICENSE-snowball.txt`). Çıktısı
  libstemmer ile aynıdır, BMP dışındaki karakterlerde de.
- `Deasciify`, Deniz Yüret'in turkish.el karar listelerini kullanır (MIT,
  paketteki `LICENSE-deasciify.txt`).
- `Tokenize` konumları UTF-16 `char` değil, kod noktası sayar.
