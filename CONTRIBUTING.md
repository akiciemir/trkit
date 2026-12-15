# Contributing

## The one rule

Rules live in code, exceptions live in data, tests live in vectors.

| You want to | Change |
|---|---|
| fix behaviour for one word | `data/exceptions.toml` + a line in `data/vectors/suffix.json` |
| change a general rule | `docs/spec/` first, then every port and vector |
| add a golden case | the matching `data/vectors/*.json` file |

A port is finished only when its conformance run is green (spec 06):

```
python packages/python/conformance/run.py --data data
```

## Data changes

`data/` is the single source of truth. After editing a TOML file:

```
python -X utf8 tools/gen_manifest.py      # refresh sha256 + VERSION
python -X utf8 tools/sync_data.py         # copy into every port
python -X utf8 tools/gen_vectors.py       # regenerate suffix/numbers/search vectors
```

`gen_manifest.py --check` and `sync_data.py --check` are CI gates.

## Tests

Python uses stdlib `unittest` only (no dev dependencies):

```
cd packages/python
PYTHONPATH=src python -m unittest discover -s tests
```

Keep the suite green before sending a change. Add a vector for every new
behaviour; the vectors are the cross-language contract.
