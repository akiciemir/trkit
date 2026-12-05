# trkit for Java

Turkish text hygiene for Java 17+: Turkish-aware casing, cleaning, ASCII folding,
slugs, mojibake repair, noun suffixes, number readings and search keys.
It implements trkit spec 1.0.0 and passes the shared conformance vectors.
It has no runtime dependencies, only the JDK.

Maven coordinates (not published yet): `io.github.akiciemir:trkit`. JPMS module: `io.github.akiciemir.trkit`.

## Usage

```java
import io.github.akiciemir.trkit.SuffixKind;
import io.github.akiciemir.trkit.TrKit;

TrKit.lower("ISPARTA");                       // "ısparta"
TrKit.upper("istanbul");                      // "İSTANBUL"
TrKit.title("ankara'nın kitapları");          // "Ankara'nın Kitapları"
TrKit.slug("Çığlık Şöleni 2026!");            // "ciglik-soleni-2026"
TrKit.fold("IŞIK");                           // "isik"
TrKit.fixMojibake("Ã§alÄ±ÅŸma");             // "çalışma"
TrKit.suffix("kitap", SuffixKind.ACC);        // "kitabı"
TrKit.suffix("Ankara", "ablative");           // "Ankara'dan" (aliases accepted)
TrKit.suffix("TBMM", "dat");                  // "TBMM'ye"
TrKit.numwords(45);                           // "kırk beş"
TrKit.searchKey("İstanbul'da");               // "istanbul'da"
TrKit.searchTokens("2026 yılı İstanbul");     // [[2026, 2026, 2026], [yılı, yili, yili], ...]
TrKit.tokenize("İstanbul'da 1.000,50.");   // [Token[text=İstanbul'da, start=0, end=11, kind=word], ...]
TrKit.stem("kitapları");                    // "kitap"
TrKit.deasciify("Turkce karakterleri duzelt"); // "Türkçe karakterleri düzelt"
```

Options are records. `null` fields fall back to the defaults:

```java
TrKit.slug("a b", new TrKit.SlugOptions("_", "", 40, 1, null));
TrKit.clean(s, new TrKit.CleanOptions("NFC", true, true, /*directions*/ true, /*keepZwnj*/ false));
TrKit.normalize(s, new TrKit.NormalizeOptions(/*mojibake*/ true, /*fold*/ false, false, null));
```

Every function returns `""` for `""`. A `null` input, an unknown suffix kind
(`SuffixKind.parse`) or an invalid option throws `IllegalArgumentException`.
The data accessors are `exceptions()`, `abbreviations()`, `letters()`,
`stopwords()`, `loadExceptions(overrides)`, `dataPath()` and `dataManifest()`.
They read the JSON exports bundled under `io/github/akiciemir/trkit/data/`.

## Build, test, conformance

Maven is not required. `build.ps1` uses plain `javac`/`java`, and it runs on
Windows PowerShell 5.1 and on PowerShell 7 on any OS:

```
cd packages/java
powershell -File build.ps1        # or: pwsh -File build.ps1
```

The script does these steps in order. The first failure stops it:

1. Compile `src/main/java` with `javac --release 17 -Xlint:all -Werror` into `build/main`.
2. Copy `data/json/*.json` and `data/MANIFEST.json` into the class output as resources.
3. Run `java --describe-module` to check the JPMS descriptor.
4. Compile `conformance/` and `tests/`, then run `SelfTest`.
5. Run the conformance runner on `data/`, then on `../../data` with `--quiet`.

Run the conformance runner by hand:

```
java -cp "build/main;build/test" io.github.akiciemir.trkit.ConformanceMain --data data [--module suffix] [--json] [--quiet]
```

Use `:` as the classpath separator on Linux and macOS. The exit codes follow
spec 06: 0 means everything passed or was xfail, 1 means a mismatch, 2 means a
vector or schema error. `SelfTest` covers case, normalize, suffix, numbers and
search. It also checks the MANIFEST sha256 hashes of the four TOML files and
runs a fixed-seed property pass with `java.util.Random(0xC0FFEE)`.

Refresh the data copy from the repository root with
`python -X utf8 tools/sync_data.py java`.

`pom.xml` exists for publishing to Maven Central later (`mvn -Prelease deploy`).
CI does not use it.

## Known limits

- JUnit 5 is not used. The build machine is offline, so the tests are a
  zero-dependency `SelfTest` main instead.
- `unicodeVersion()` reports the JDK's tables: 13.0.0 on JDK 17, 15.0.0 on
  JDK 21 and 16.0.0 on JDK 24+. NFC/NFD come from `java.text.Normalizer`. The
  spec targets 16.0.0, but no vector depends on that difference.
- Some Unicode properties that Java lacks are approximated: Python's
  `isdigit` (in `title`), `isalnum` (in `searchTokens`) and `Case_Ignorable`
  (Greek final sigma in `lower`). This only matters for rare non-Turkish
  characters.
- `numwords(String)` does not accept the `_` digit separators that Python's
  `int()` allows.
- `SlugOptions.maxLen` must be `>= 0`.
- `stem` embeds the Snowball 3.2.0 Turkish stemmer and runtime in the non-exported
  package `io.github.akiciemir.trkit.snowball` (BSD-3-Clause, see `COPYING` there);
  output matches libstemmer.
- `deasciify` uses Deniz Yüret's turkish.el decision lists (MIT, see
  `data/LICENSE-deasciify.txt` in the repository).
- `tokenize` offsets count code points, not UTF-16 `char`s.

---

# Türkçe

Java 17+ için Türkçe metin hijyeni: Türkçe'ye duyarlı büyük/küçük harf,
temizleme, ASCII katlama, slug, mojibake onarımı, isim ekleri, sayı okunuşları
ve arama anahtarları. trkit spec 1.0.0'ı uygular ve ortak conformance
vektörlerini geçer. Çalışma zamanı bağımlılığı yoktur, yalnızca JDK.

Maven koordinatları (henüz yayınlanmadı): `io.github.akiciemir:trkit`. JPMS
modülü: `io.github.akiciemir.trkit`.

## Kullanım

```java
import io.github.akiciemir.trkit.SuffixKind;
import io.github.akiciemir.trkit.TrKit;

TrKit.lower("ISPARTA");                       // "ısparta"
TrKit.upper("istanbul");                      // "İSTANBUL"
TrKit.title("ankara'nın kitapları");          // "Ankara'nın Kitapları"
TrKit.slug("Çığlık Şöleni 2026!");            // "ciglik-soleni-2026"
TrKit.fold("IŞIK");                           // "isik"
TrKit.fixMojibake("Ã§alÄ±ÅŸma");             // "çalışma"
TrKit.suffix("kitap", SuffixKind.ACC);        // "kitabı"
TrKit.suffix("Ankara", "ablative");           // "Ankara'dan" (aliases accepted)
TrKit.suffix("TBMM", "dat");                  // "TBMM'ye"
TrKit.numwords(45);                           // "kırk beş"
TrKit.searchKey("İstanbul'da");               // "istanbul'da"
TrKit.searchTokens("2026 yılı İstanbul");     // [[2026, 2026, 2026], [yılı, yili, yili], ...]
TrKit.tokenize("İstanbul'da 1.000,50.");   // [Token[text=İstanbul'da, start=0, end=11, kind=word], ...]
TrKit.stem("kitapları");                    // "kitap"
TrKit.deasciify("Turkce karakterleri duzelt"); // "Türkçe karakterleri düzelt"
```

Seçenekler record'dur. `null` alanlar varsayılana döner:

```java
TrKit.slug("a b", new TrKit.SlugOptions("_", "", 40, 1, null));
TrKit.clean(s, new TrKit.CleanOptions("NFC", true, true, /*directions*/ true, /*keepZwnj*/ false));
TrKit.normalize(s, new TrKit.NormalizeOptions(/*mojibake*/ true, /*fold*/ false, false, null));
```

Her fonksiyon `""` için `""` döndürür. `null` giriş, bilinmeyen sonek türü
(`SuffixKind.parse`) veya geçersiz seçenek `IllegalArgumentException` fırlatır.
Veri erişimcileri `exceptions()`, `abbreviations()`, `letters()`,
`stopwords()`, `loadExceptions(overrides)`, `dataPath()` ve `dataManifest()`.
`io/github/akiciemir/trkit/data/` altında paketlenmiş JSON çıktılarını okurlar.

## Derleme, test, conformance

Maven gerekmez. `build.ps1` düz `javac`/`java` kullanır ve Windows PowerShell
5.1 ile her işletim sisteminde PowerShell 7 üzerinde çalışır:

```
cd packages/java
powershell -File build.ps1        # or: pwsh -File build.ps1
```

Betik şu adımları sırayla yapar. İlk hata betiği durdurur:

1. `src/main/java` dizinini `javac --release 17 -Xlint:all -Werror` ile `build/main` içine derler.
2. `data/json/*.json` ve `data/MANIFEST.json` dosyalarını sınıf çıktısına kaynak olarak kopyalar.
3. JPMS tanımlayıcısını denetlemek için `java --describe-module` çalıştırır.
4. `conformance/` ve `tests/` dizinlerini derler, sonra `SelfTest` çalıştırır.
5. Conformance runner'ı önce `data/` üzerinde, sonra `--quiet` ile `../../data` üzerinde çalıştırır.

Conformance runner'ı elle çalıştırın:

```
java -cp "build/main;build/test" io.github.akiciemir.trkit.ConformanceMain --data data [--module suffix] [--json] [--quiet]
```

Linux ve macOS'ta sınıf yolu ayırıcısı olarak `:` kullanın. Çıkış kodları spec
06'yı izler: 0 her şey geçti veya xfail, 1 uyuşmazlık, 2 vektör veya şema
hatası. `SelfTest` case, normalize, suffix, numbers ve search kapsar. Ayrıca
dört TOML dosyasının MANIFEST sha256 özetlerini denetler ve
`java.util.Random(0xC0FFEE)` ile sabit tohumlu bir property turu çalıştırır.

Veri kopyasını depo kökünden `python -X utf8 tools/sync_data.py java` ile
yenileyin.

`pom.xml` ileride Maven Central'a yayınlamak için var (`mvn -Prelease deploy`).
CI onu kullanmaz.

## Bilinen sınırlar

- JUnit 5 kullanılmaz. Derleme makinesi çevrimdışı olduğu için testler
  bağımlılıksız bir `SelfTest` main'idir.
- `unicodeVersion()` JDK'nın tablolarını bildirir: JDK 17'de 13.0.0, JDK 21'de
  15.0.0, JDK 24+ üzerinde 16.0.0. NFC/NFD `java.text.Normalizer`'dan gelir.
  Spec 16.0.0'ı hedefler ama hiçbir vektör bu farka bağlı değildir.
- Java'nın eksik bıraktığı bazı Unicode özellikleri yaklaşıklanır: Python'un
  `isdigit` (`title` içinde), `isalnum` (`searchTokens` içinde) ve
  `Case_Ignorable` (`lower` içinde Yunanca final sigma). Bu yalnızca nadir
  Türkçe olmayan karakterlerde önemlidir.
- `numwords(String)` Python'un `int()` kabul ettiği `_` rakam ayırıcılarını
  kabul etmez.
- `SlugOptions.maxLen` `>= 0` olmalıdır.
- `stem`, Snowball 3.2.0 Türkçe kök bulucusunu ve runtime'ını export edilmeyen
  `io.github.akiciemir.trkit.snowball` paketine gömer (BSD-3-Clause, oradaki `COPYING`);
  çıktı libstemmer ile aynıdır.
- `deasciify`, Deniz Yüret'in turkish.el karar listelerini kullanır (MIT, depodaki
  `data/LICENSE-deasciify.txt`).
- `tokenize` konumları UTF-16 `char` değil, kod noktası sayar.
