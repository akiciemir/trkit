# trkit for C# / .NET

English | [Türkçe](https://github.com/akiciemir/trkit/blob/main/packages/csharp/README.tr.md)

Turkish text hygiene for .NET 8+: Turkish-aware casing, cleaning, ASCII folding,
slugs, mojibake repair, noun suffixes, number readings, tokens, stems and search keys.
It implements trkit spec 1.0.0 and passes the shared conformance vectors.
It has no dependencies, only the .NET runtime. It is trimming and Native AOT compatible.

NuGet package: `TrKit`. Namespace: `TrKit`.

```
dotnet add package TrKit
```

## Usage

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
Text.Suffix("Ankara", "ablative");            // "Ankara'dan" (aliases accepted)
Text.Suffix("TBMM", "dat");                   // "TBMM'ye"
Text.Numwords(45);                            // "kırk beş"
Text.SearchKey("İstanbul'da");                // "istanbul'da"
Text.SearchTokens("2026 yılı İstanbul");      // [SearchToken { Display = 2026, Key = 2026, Stem = 2026 }, ...]
Text.Tokenize("İstanbul'da 1.000,50.");       // [Token { Text = İstanbul'da, Start = 0, End = 11, Kind = word }, ...]
Text.Stem("kitapları");                       // "kitap"
Text.Deasciify("Turkce karakterleri duzelt"); // "Türkçe karakterleri düzelt"
```

Options are records with `init` properties. Unset properties keep the defaults:

```csharp
Text.Slug("a b", new SlugOptions { Sep = "_", MaxLen = 40 });
Text.Clean(s, new CleanOptions { Directions = true });
Text.Normalize(s, new NormalizeOptions { Mojibake = true, Fold = true });
```

Every function is pure and thread-safe and returns `""` for `""`. A `null`
input, an unknown suffix kind (`SuffixKinds.Parse`) or an invalid option throws
an `ArgumentException`. The data accessors are `Exceptions()`, `Abbreviations()`,
`Letters()`, `Stopwords()`, `LoadExceptions(overrides)` and `DataManifest()`.
They read the JSON exports embedded in the assembly.

## Build, test, conformance

```
cd packages/csharp
dotnet test tests                                    # unit and property tests
dotnet run --project conformance -- --data data      # [--module suffix] [--json] [--quiet]
dotnet pack src/TrKit -c Release
```

The exit codes of the conformance runner follow spec 06: 0 means everything
passed or was xfail, 1 means a mismatch, 2 means a vector or schema error.
The tests cover case, normalize, suffix, numbers, search and data. They also
check the MANIFEST sha256 hashes and run the spec properties over a fixed-seed
corpus.

Refresh the data copy from the repository root with
`python -X utf8 tools/sync_data.py csharp`.

## Known limits

- `UnicodeVersion()` reports the runtime's character tables: 15.0.0 on .NET 8,
  15.1.0 on .NET 9 and 16.0.0 on .NET 10+. NFC/NFD come from
  `string.Normalize` (ICU). The spec targets 16.0.0, but no vector depends on
  that difference.
- Python's `isdigit` is read from `CharUnicodeInfo.GetDigitValue`, and
  `Case_Ignorable` (Greek final sigma in `Lower`) is approximated from general
  categories. This only matters for rare non-Turkish characters.
- `Numwords(string)` reads ASCII numbers only: an optional sign, digits and
  `.`/`,` groups.
- `Stem` embeds the Snowball 3.2.0 Turkish stemmer and runtime as internal
  classes (BSD-3-Clause, `LICENSE-snowball.txt` in the package); output matches
  libstemmer, also for characters outside the BMP.
- `Deasciify` uses Deniz Yüret's turkish.el decision lists (MIT,
  `LICENSE-deasciify.txt` in the package).
- `Tokenize` offsets count code points, not UTF-16 `char`s.
