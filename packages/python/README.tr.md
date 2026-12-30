# trkit (Python port)

[English](https://github.com/akiciemir/trkit/blob/main/packages/python/README.md) | Türkçe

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
trkit.suffix("araba", "acc")            # 'arabayı'
trkit.suffix("araba", "poss")           # 'arabası'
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
