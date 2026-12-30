<a id="readme-top"></a>

[![Contributors][contributors-shield]][contributors-url]
[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![License][license-shield]][license-url]

<br />
<div align="center">
  <h3 align="center">trkit</h3>

  <p align="center">
    Programcılar için Türkçe metin hijyeni. Python, Go, Rust, JavaScript/TypeScript, PHP, Java, C# ve Ruby'de doğru büyük/küçük harf, normalizasyon, slug, isim ekleri ve arama ön işleme.
    <br />
    <a href="#usage"><strong>Belgelere göz at »</strong></a>
    <br />
    <br />
    <a href="https://github.com/akiciemir/trkit/issues/new?labels=bug">Hata Bildir</a>
    &middot;
    <a href="https://github.com/akiciemir/trkit/issues/new?labels=enhancement">Özellik İste</a>
    <br />
    <a href="README.md">English</a> | Türkçe
  </p>
</div>

<details>
  <summary>İçindekiler</summary>
  <ol>
    <li><a href="#about-the-project">Proje Hakkında</a><ul><li><a href="#built-with">Kullanılan Teknolojiler</a></li></ul></li>
    <li><a href="#getting-started">Başlarken</a><ul><li><a href="#installation">Kurulum</a></li></ul></li>
    <li><a href="#usage">Kullanım</a></li>
    <li><a href="#roadmap">Yol Haritası</a></li>
    <li><a href="#contributing">Katkı</a></li>
    <li><a href="#license">Lisans</a></li>
    <li><a href="#contact">İletişim</a></li>
    <li><a href="#acknowledgments">Teşekkürler</a></li>
  </ol>
</details>

<a id="about-the-project"></a>

## Proje Hakkında

Sıfır çalışma zamanı bağımlılığı, tek spec, tek test vektörü kümesi, her yerde aynı çıktı.

> Spec v1.0.0, sekiz portun hepsi 0.7.0. **0.7.0'da kırıcı değişiklik:** `suffix(kelime, "acc")` artık belirtme hâlini verir (`araba → arabayı`); eskiden verdiği iyelik (`arabası`) yeni `poss` türündedir. 0.6.0 başka birçok `suffix` çıktısını düzeltti; 0.5.x ile saklanan sonuçlar farklı olabilir. Tasarım notları: [`docs/PLAN.md`](docs/PLAN.md).

### Durum

| Modül | Python | Go | JS | PHP | Java | Rust | C# | Ruby |
|---|---|---|---|---|---|---|---|---|
| `case` (lower / upper / title / casefold) | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `normalize` (clean / fold / slug / mojibake) | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `suffix`, `numbers`, `search` | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |
| `tokenize`, `stem`, `deasciify` | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 | ✅ %100 |

"%100" = bu portun kendi conformance çalıştırıcısında `data/vectors/*.json`
içindeki her kayıt geçiyor (`mojibake.json` içindeki bir `xfail` tüm portlarda
ortak). Kendi conformance koşusu yeşil olmayan port bitmiş sayılmaz.

### Neden var

Python Türkçeyi her gün üç yerde yanlış yapar:

```python
>>> "I".lower()
'i'                      # Turkish: 'ı'   ← silent data corruption
>>> "İ".lower()
'i̇'                # 'i' + COMBINING DOT ABOVE (U+0307)
>>> "ankara'nın".title()
"Ankara'Nın"            # Turkish: "Ankara'nın"
>>> "IŞIK".casefold()
'işik'             # index key ≠ query key → search finds nothing
```

JavaScript'te doğru temel var ama varsayılan yanlış:

```javascript
> "I".toLowerCase()                             // "i"  ✗
> "IŞIK".toLocaleLowerCase('tr')                 // "ışık" ✓ — you must remember
> "ankara'nın".replace(/\b\w/g, c => c.toUpperCase())  // "Ankara'NıN"  ✗
```

Go:

```go
strings.ToLower("IŞIK")                  // "işik"  ✗ (I→i)
strings.Title("ankara'nın kitapları")   // "Ankara'Nın Kitapları"  ✗
```

PHP:

```php
strtolower("IŞIK");                            // "iŞik"  ✗ strtolower is ASCII-only
mb_strtolower("IŞIK");                         // "işik"  ✗ no Turkish rule
```

Java:

```java
"I".toLowerCase();                                  // "i"  ✗
"I".toLowerCase(Locale.forLanguageTag("tr"));        // "ı"  ✓
```

Çözüm "doğru çağrıyı hatırlamak" değil — kütüphane kullanmak.

### Ne yapar

```python
import trkit as tr

tr.lower("IŞIK İSTANBUL")          # "ışık istanbul"
tr.title("ankara'nın kitapları")   # "Ankara'nın Kitapları"
tr.slug("Çığlık Şöleni 2026!")     # "ciglik-soleni-2026"
tr.suffix("kitap", "acc")          # "kitabı"
tr.suffix("araba", "acc")          # "arabayı"
tr.suffix("araba", "poss")         # "arabası"
tr.suffix("Ankara", "abl")         # "Ankara'dan"
tr.search_key("IŞIK")              # "isik"   (index and query, same function)
```

Aynı fonksiyonlar her portta aynı adla, aynı varsayılanla ve bayt bayt aynı
çıktıyla bulunur — ortak test vektörü kümesi bunu zorunlu kılar.

| Modül | Yaptığı |
|---|---|
| `case` | Türkçe'ye duyarlı `lower` / `upper` / `title` / `casefold` |
| `normalize` | NFC, görünmez karakter temizliği, tırnak/çizgi birleştirme, ASCII katlama, `slug`, mojibake onarımı |
| `suffix` | isim ekleri: çoğul, iyelik, hâl (`kitap → kitabın → kitaptan`) |
| `search` | `search_key`, F5 gövdeleme, Meilisearch / SQLite FTS5 / MariaDB / Postgres tarifleri |

#### Kapsam dışı

Tam morfolojik çözümleme, lemmatizasyon, POS etiketleme, fiil çekimi, yazım
denetimi. Bunlar Zemberek ve Zeyrek'in işi —
[Zemberek'in son sürümü Temmuz 2019](https://github.com/ahmetaa/zemberek-nlp),
[Zeyrek hâlâ alpha](https://pypi.org/project/zeyrek/). trkit metnin *nasıl
gösterildiği ve indekslendiği* ile ilgilenir, *nasıl ayrıştırıldığı* ile değil.

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="built-with"></a>

### Kullanılan Teknolojiler

* [![Python][Python-badge]][Python-url]
* [![Go][Go-badge]][Go-url]
* [![Rust][Rust-badge]][Rust-url]
* [![TypeScript][TypeScript-badge]][TypeScript-url]
* [![PHP][PHP-badge]][PHP-url]
* [![Java][Java-badge]][Java-url]
* [![C#][CSharp-badge]][CSharp-url]
* [![Ruby][Ruby-badge]][Ruby-url]

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="getting-started"></a>

## Başlarken

<a id="installation"></a>

### Kurulum

```
pip install trkit-aea              # Python >= 3.11, no dependencies
go get github.com/akiciemir/trkit/packages/go
npm install trkit-aea
composer require akiciemir/trkit
// Maven: io.github.akiciemir:trkit
cargo add trkit                    # Rust >= 1.80, no dependencies
dotnet add package TrKit           # .NET >= 8, no dependencies
gem install trkit                  # Ruby >= 3.1, no dependencies
```

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="usage"></a>

## Kullanım

### Belgeler

| | |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | tam uygulama planı (5 dil, yol haritası, riskler) |
| [`docs/spec/`](docs/spec/) | **normatif** davranış spec'i — her portun uyguladığı sözleşme |
| [`README.md`](README.md) | İngilizce kullanım kılavuzu |
| [`data/vectors/`](data/) | ortak altın test vektörleri (dilden bağımsız JSON) |

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="roadmap"></a>

## Yol Haritası

- [x] Python, Go, Rust, JavaScript/TypeScript, PHP ve Java portları (0.5.0)
- [x] C# portu (`packages/csharp`, NuGet `TrKit` 0.5.0)
- [x] Ruby portu (`packages/ruby`, gem `trkit` 0.5.1)
- [x] Tek spec ve ortak test vektörleri
- [x] Python referansına karşı portlar arası diferansiyel fuzz (`tools/fuzz_ports.py`, CI'da her gece)

Önerilen özelliklerin (ve bilinen sorunların) tam listesi için [açık issue'lara](https://github.com/akiciemir/trkit/issues) bakın.

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="contributing"></a>

## Katkı

Kurallar kodda, istisnalar veride yaşar. Bir sonek kuralını bozan kelime eklemek **kod gerektirmez**: `data/exceptions.toml` dosyasına kelimeyi, `data/vectors/suffix.json` dosyasına bir satır ekleyin.

Katkılarınızı bekliyoruz. Önce [CONTRIBUTING.md](CONTRIBUTING.md) dosyasını (İngilizce) okuyun, sonra:

1. Projeyi fork edin
2. Özellik dalınızı açın (`git checkout -b feature/AmazingFeature`)
3. Değişikliklerinizi commit edin (`git commit -m 'feat: add AmazingFeature'`)
4. Dalı push edin (`git push origin feature/AmazingFeature`)
5. Bir Pull Request açın

### En çok katkı verenler:

<a href="https://github.com/akiciemir/trkit/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=akiciemir/trkit" alt="contrib.rocks image" />
</a>

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="license"></a>

## Lisans

Apache-2.0 lisansıyla dağıtılır. Ayrıntılar için [`LICENSE.md`](LICENSE.md) dosyasına bakın.

Vikipedi'den türetilen test vektörleri ayrı lisanslıdır (CC BY-SA 4.0) ve öyle işaretlenmiştir.

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="contact"></a>

## İletişim

Emir Akıcı - [akici.is-a.dev](https://akici.is-a.dev) - [@akiciemir](https://github.com/akiciemir)

Proje Bağlantısı: [https://github.com/akiciemir/trkit](https://github.com/akiciemir/trkit)

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

<a id="acknowledgments"></a>

## Teşekkürler

* Deniz Yüret for the deasciifier data (MIT)
* [Best-README-Template](https://github.com/othneildrew/Best-README-Template)
* [Img Shields](https://shields.io)

<p align="right">(<a href="#readme-top">başa dön</a>)</p>

[contributors-shield]: https://img.shields.io/github/contributors/akiciemir/trkit.svg?style=for-the-badge
[contributors-url]: https://github.com/akiciemir/trkit/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/akiciemir/trkit.svg?style=for-the-badge
[forks-url]: https://github.com/akiciemir/trkit/network/members
[stars-shield]: https://img.shields.io/github/stars/akiciemir/trkit.svg?style=for-the-badge
[stars-url]: https://github.com/akiciemir/trkit/stargazers
[issues-shield]: https://img.shields.io/github/issues/akiciemir/trkit.svg?style=for-the-badge
[issues-url]: https://github.com/akiciemir/trkit/issues
[license-shield]: https://img.shields.io/github/license/akiciemir/trkit.svg?style=for-the-badge
[license-url]: https://github.com/akiciemir/trkit/blob/main/LICENSE.md
[Python-badge]: https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white
[Python-url]: https://www.python.org/
[Go-badge]: https://img.shields.io/badge/Go-00ADD8?style=for-the-badge&logo=go&logoColor=white
[Go-url]: https://go.dev/
[Rust-badge]: https://img.shields.io/badge/Rust-000000?style=for-the-badge&logo=rust&logoColor=white
[Rust-url]: https://www.rust-lang.org/
[CSharp-badge]: https://img.shields.io/badge/C%23-512BD4?style=for-the-badge&logo=dotnet&logoColor=white
[CSharp-url]: https://dotnet.microsoft.com/
[Ruby-badge]: https://img.shields.io/badge/Ruby-CC342D?style=for-the-badge&logo=ruby&logoColor=white
[Ruby-url]: https://www.ruby-lang.org/
[TypeScript-badge]: https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white
[TypeScript-url]: https://www.typescriptlang.org/
[PHP-badge]: https://img.shields.io/badge/PHP-777BB4?style=for-the-badge&logo=php&logoColor=white
[PHP-url]: https://www.php.net/
[Java-badge]: https://img.shields.io/badge/Java-ED8B00?style=for-the-badge&logo=openjdk&logoColor=white
[Java-url]: https://openjdk.org/
