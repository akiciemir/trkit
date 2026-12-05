# trkit (Python port)

Turkish text hygiene for programmers — correct casing, normalization and
slugs, zero runtime dependencies, Python ≥ 3.11.

```python
import trkit

trkit.lower("ISPARTA")                  # 'ısparta'   (str.lower -> 'isparta')
trkit.upper("i")                        # 'İ'
trkit.title("ankara'nın kitapları")     # "Ankara'nın Kitapları"
trkit.casefold("IŞIK")                  # 'isik'
trkit.slug("Çığlık Şöleni 2026!")       # 'ciglik-soleni-2026'
trkit.fix_mojibake("Ã§iÃ§lÃ¼k")         # 'çiçlük'
trkit.suffix("kitap", "acc")            # 'kitabı'
trkit.suffix("Ankara", "abl")           # "Ankara'dan"
trkit.numwords(45)                      # 'kırk beş'
trkit.search_key("IŞIK")                # 'isik'
trkit.search_tokens("İstanbul'da")      # [['İstanbul'da', "istanbul'da", 'istan']]
```

Modules: `case`, `normalize` (fold/slug/mojibake), `suffix` + `numwords`,
`search` (`search_key`, `stem_f5`, `search_tokens`, `meilisearch_preset`).

Install from this monorepo:

```powershell
pip install -e packages/python
```

Run the tests and the shared vector suite:

```powershell
$env:PYTHONPATH = "packages\python\src"
python -m unittest discover -s packages\python\tests
python packages\python\conformance\run.py
```

The specification is [`docs/spec/`](../../docs/spec/); the project README is
[the repository root README](../../README.md). Status of every port: there.

---

# Türkçe

Programcılar için Türkçe metin hijyeni — doğru büyük/küçük harf, normalizasyon
ve slug üretimi; sıfır çalışma zamanı bağımlılığı, Python ≥ 3.11.

```python
import trkit

trkit.lower("ISPARTA")                  # 'ısparta'   (str.lower -> 'isparta')
trkit.upper("i")                        # 'İ'
trkit.title("ankara'nın kitapları")     # "Ankara'nın Kitapları"
trkit.casefold("IŞIK")                  # 'isik'
trkit.slug("Çığlık Şöleni 2026!")       # 'ciglik-soleni-2026'
trkit.fix_mojibake("Ã§iÃ§lÃ¼k")         # 'çiçlük'
trkit.suffix("kitap", "acc")            # 'kitabı'
trkit.suffix("Ankara", "abl")           # "Ankara'dan"
trkit.numwords(45)                      # 'kırk beş'
trkit.search_key("IŞIK")                # 'isik'
trkit.search_tokens("İstanbul'da")      # [['İstanbul'da', "istanbul'da", 'istan']]
```

Modüller: `case`, `normalize` (fold/slug/mojibake), `suffix` + `numwords`,
`search` (`search_key`, `stem_f5`, `search_tokens`, `meilisearch_preset`).

Bu monorepo'dan kurulum:

```powershell
pip install -e packages/python
```

Testleri ve ortak vektör kümesini çalıştırın:

```powershell
$env:PYTHONPATH = "packages\python\src"
python -m unittest discover -s packages\python\tests
python packages\python\conformance\run.py
```

Spec [`docs/spec/`](../../docs/spec/); proje README'si
[depo kökü README](../../README.md). Tüm portların durumu: orada.