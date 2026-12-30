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
    Turkish text hygiene for programmers. Correct casing, normalization, slugging, noun suffixes and search preprocessing in Python, Go, Rust, JavaScript/TypeScript, PHP, Java, C# and Ruby.
    <br />
    <a href="#usage"><strong>Explore the docs »</strong></a>
    <br />
    <br />
    <a href="https://github.com/akiciemir/trkit/issues/new?labels=bug">Report Bug</a>
    &middot;
    <a href="https://github.com/akiciemir/trkit/issues/new?labels=enhancement">Request Feature</a>
    <br />
    English | <a href="README.tr.md">Türkçe</a>
  </p>
</div>

<details>
  <summary>Table of Contents</summary>
  <ol>
    <li><a href="#about-the-project">About The Project</a><ul><li><a href="#built-with">Built With</a></li></ul></li>
    <li><a href="#getting-started">Getting Started</a><ul><li><a href="#installation">Installation</a></li></ul></li>
    <li><a href="#usage">Usage</a></li>
    <li><a href="#roadmap">Roadmap</a></li>
    <li><a href="#contributing">Contributing</a></li>
    <li><a href="#license">License</a></li>
    <li><a href="#contact">Contact</a></li>
    <li><a href="#acknowledgments">Acknowledgments</a></li>
  </ol>
</details>

<a id="about-the-project"></a>

## About The Project

Zero runtime dependencies, one spec, one set of test vectors, identical output everywhere.

> Spec v1.0.0, all eight ports 0.7.0. **Breaking in 0.7.0:** `suffix(word, "acc")` now gives the accusative (`araba → arabayı`); the possessive it used to give (`arabası`) is the new kind `poss`. 0.6.0 corrected many other `suffix` outputs, so stored results from 0.5.x can differ. Design notes: [`docs/PLAN.md`](docs/PLAN.md).

### Status

| Module | Python | Go | JS | PHP | Java | Rust | C# | Ruby |
|---|---|---|---|---|---|---|---|---|
| `case` (lower / upper / title / casefold) | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `normalize` (clean / fold / slug / mojibake) | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `suffix`, `numbers`, `search` | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |
| `tokenize`, `stem`, `deasciify` | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% |

"100%" = every record in `data/vectors/*.json` passes in this port's own
conformance runner (one `xfail` in `mojibake.json` is shared by all ports).
Ports stay unfinished until their own conformance run is green.

### Why this exists

Python gets Turkish wrong in three places, every single day:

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

JavaScript has the right primitive but the wrong default:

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

The fix is never "remember the right call" — it's a library.

### What it does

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

The same functions exist in every port, with the same names, the same defaults
and byte-identical output — enforced by a shared test-vector suite.

| Module | Does |
|---|---|
| `case` | Turkish-aware `lower` / `upper` / `title` / `casefold` |
| `normalize` | NFC, invisible-character cleanup, quote/dash unification, ASCII folding, `slug`, mojibake repair |
| `suffix` | noun suffixes: plural, possessive, case (`kitap → kitabın → kitaptan`) |
| `search` | `search_key`, F5 stemming, Meilisearch / SQLite FTS5 / MariaDB / Postgres recipes |

#### Explicitly not

Full morphological analysis, lemmatization, POS tagging, verb conjugation,
spell checking. That is Zemberek's and Zeyrek's job — and
[Zemberek's last release was July 2019](https://github.com/ahmetaa/zemberek-nlp),
[Zeyrek is still alpha](https://pypi.org/project/zeyrek/). trkit is about how
text is *displayed and indexed*, not how it is *parsed*.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="built-with"></a>

### Built With

* [![Python][Python-badge]][Python-url]
* [![Go][Go-badge]][Go-url]
* [![Rust][Rust-badge]][Rust-url]
* [![TypeScript][TypeScript-badge]][TypeScript-url]
* [![PHP][PHP-badge]][PHP-url]
* [![Java][Java-badge]][Java-url]
* [![C#][CSharp-badge]][CSharp-url]
* [![Ruby][Ruby-badge]][Ruby-url]

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="getting-started"></a>

## Getting Started

<a id="installation"></a>

### Installation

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

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="usage"></a>

## Usage

### Documentation

| | |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | full implementation plan (5 languages, roadmap, risks) |
| [`docs/spec/`](docs/spec/) | **normative** behaviour specification — the contract every port implements |
| [Türkçe](README.tr.md) | Turkish user guide |
| [`data/vectors/`](data/) | shared golden test vectors (language-independent JSON) |

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="roadmap"></a>

## Roadmap

- [x] Python, Go, Rust, JavaScript/TypeScript, PHP and Java ports (0.5.0)
- [x] C# port (`packages/csharp`, NuGet `TrKit` 0.5.0)
- [x] Ruby port (`packages/ruby`, gem `trkit` 0.5.1)
- [x] One spec and one shared set of test vectors
- [x] Cross-port differential fuzzing against the Python reference (`tools/fuzz_ports.py`, nightly in CI)

See the [open issues](https://github.com/akiciemir/trkit/issues) for a full list of proposed features (and known issues).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="contributing"></a>

## Contributing

Rules live in code, exceptions live in data. Adding a word that breaks a suffix rule requires **no code**: add it to `data/exceptions.toml` and a line to `data/vectors/suffix.json`.

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, then:

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'feat: add AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Top contributors:

<a href="https://github.com/akiciemir/trkit/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=akiciemir/trkit" alt="contrib.rocks image" />
</a>

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="license"></a>

## License

Distributed under the Apache-2.0 License. See [`LICENSE.md`](LICENSE.md) for more information.

Wikipedia-derived test vectors are licensed separately (CC BY-SA 4.0) and marked as such.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="contact"></a>

## Contact

Emir Akıcı - [akici.is-a.dev](https://akici.is-a.dev) - [@akiciemir](https://github.com/akiciemir)

Project Link: [https://github.com/akiciemir/trkit](https://github.com/akiciemir/trkit)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<a id="acknowledgments"></a>

## Acknowledgments

* Deniz Yüret for the deasciifier data (MIT)
* [Best-README-Template](https://github.com/othneildrew/Best-README-Template)
* [Img Shields](https://shields.io)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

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
