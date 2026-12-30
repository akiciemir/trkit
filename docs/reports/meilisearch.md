# Meilisearch W5 acceptance — real-index check

PLAN §12 W5 acceptance: **`ISIK` must find `ışık` in a real Meilisearch index when
documents and queries go through trkit (`search_key` / `meilisearch_preset`)**, with
plain indexing shown for comparison. Spec: `docs/spec/04-search.md` §1, §5. Script:
`tools/bench/meili_check.py` (stdlib `urllib` only; trkit imported from
`packages/python/src`, not installed). CI: `.github/workflows/meilisearch.yml`.

## Pinned version

**Meilisearch v1.12.0** (`getmeili/meilisearch:v1.12.0` service container in CI;
`meilisearch-windows-amd64.exe` v1.12.0 downloaded to a temp dir **outside** the repo
for the local run; no binaries in the repo). v1.12.0 is the first version accepting
every `meilisearch_preset()` key (`separatorTokens`, `prefixSearch`, `stopWords`,
`synonyms`, `typoTolerance`, spec 04 §5). Nothing in `packages/**`, `data/**`, or
existing workflows was modified.

## What the script does

1. Creates a temporary index (`trkit-check-<hex>`, primaryKey `id`); **deletes it in `finally`.**
2. Applies `trkit.meilisearch_preset()`, adapting two key/value mismatches to the
   engine (spec key vs Meilisearch API; cannot change `packages/**`):
   - `separatorToIndex` → `separatorTokens` (same value `["'", "-"]`)
   - `prefixSearch: "last"` → `"indexingTime"` (Meilisearch v1.12 accepts only
     `indexingTime` | `disabled`; observed error `invalid_settings_prefix_search`)
   - `PATCH /indexes/{uid}/settings` (Meilisearch v1.59 rejects `PUT` here; v1.12 accepts `PATCH`)
3. Indexes 16 docs: 6 fixed (`ışık`, `Işık`, `IŞIK`, `ısı`, `İstanbul`, `ığdır`) +
   10 sentences from `data/corpus/sample.tr.txt`. Each doc keeps raw `title` plus a
   **`search_key`** field = `trkit.search_key(text)`.
4. Runs 7 ASCII-keyboard queries, each **raw** (against `title`) and **through
   `trkit.search_key`** (against `search_key`): `ISIK`, `isik`, `ISI`, `istanbul`,
   `ISTANBUL`, `igdir`, `IGDIR`.
5. Prints recall table; **exits 0 only if trkit recall == 100%.**

## Exact commands run (local, real)

```powershell
# PowerShell 5.1; binary outside the repo; no &&
mkdir %TEMP%\meili112
curl -sSL --ssl-no-revoke --retry 3 -o meilisearch.exe `
  https://github.com/meilisearch/meilisearch/releases/download/v1.12.0/meilisearch-windows-amd64.exe
%TEMP%\meili112\meilisearch.exe `
  --master-key trkit-local-key `
  --db-path %TEMP%\meili112\db `
  --http-addr 127.0.0.1:7701
# (server started in background; killed after the run)
python -X utf8 tools/bench/meili_check.py --url http://127.0.0.1:7701 --key trkit-local-key
```

## Real output (local run, v1.12.0)

```
meilisearch 1.12.0 at http://127.0.0.1:7701, index trkit-check-8aff3d2d
documents: 16 (6 fixed, rest from sample.tr.txt)
queries: 7

query       expect  raw id  raw     key id  key
----------------------------------------------
ISIK         1,2,3  1       hit     1       hit
isik         1,2,3  1       hit     1       hit
ISI              4  4       hit     4       hit
istanbul         5  5       hit     5       hit
ISTANBUL         5  5       hit     5       hit
igdir            6  6       hit     6       hit
IGDIR            6  6       hit     6       hit

raw recall:   7/7 (100%)
trkit recall: 7/7 (100%)
EXIT:0
```

Temporary index deleted on exit (`DELETE /indexes/trkit-check-*`).

## PLAN §12 W5 acceptance result

- **`ISIK` → `ışık` on a real Meilisearch index: satisfied.** With documents and
  queries through trkit (`search_key` + `meilisearch_preset`, adapted keys above),
  `ISIK` hits ids `1,2,3` (`ışık`, `Işık`, `IŞIK`).
- **trkit recall 100%** (`7/7`, exit code 0). Script exits non-zero otherwise.
- raw-query recall on `title` (raw column): `7/7` on this pinned version — see next section.

## Plain-indexing comparison — honest finding (CONFLICT with requirement)

The requirement asks that **plain indexing be shown to fail for comparison**. On the
pinned **v1.12.0** engine, it does **not** fail. Meilisearch ships its own Unicode
normalization that already folds Turkish `ı/İ/i/I`, `ş→s`, `ğ→g`, `ç→c`, `ö→o`,
`ü→u`, so plain indexing reaches 100% for these queries.

Separate **plain** index on v1.12.0 (no preset, no `search_key`, raw query, verified
live in this session):

```
version 1.12.0
PLAIN:
ISIK [1, 2, 3]
isik [1, 2, 3]
ISTANBUL [5]
istanbul [5]
IGDIR [6]
igdir [6]
ISI [4, 1, 2, 3]
```

Same on **v1.59.0** (verified live; my first pinned candidate): plain `ISIK→[1,2,3]`,
`IGDIR→[6]`, `ISTANBUL→[5]`, `ISI→[4,1,2,3]`.

**Pinned version that shows plain indexing failing:** **v1.0.0** (verified live).
Predates Meilisearch's Turkish folding; no `separatorTokens`/`prefixSearch`; no
single full-settings endpoint (per-setting `PUT /settings/<name>` only); no
`attributesToSearchOn`. Plain indexing on v1.0.0:

```
version 1.0.0
ISIK [3]          # id3 IŞIK only; ışık/Işık missed
isik [3]
ISTANBUL [5]
istanbul [5]
IGDIR []          # ığdır missed
igdir []
ISI [3]           # ısı missed
```

But on v1.0.0 **`meilisearch_preset()` cannot be fully applied** (`PATCH`/`PUT`
full-settings → 405; `separatorTokens`/`prefixSearch` unknown), conflicting with the
"applies `meilisearch_preset()`" requirement and spec 04 §5. trkit recall still hits
100% on v1.0.0 via the `search_key` field, but that is not what the requirement pins.

**No pinned Meilisearch version satisfies all three simultaneously:** full preset
application requires v1.12+, which no longer lets plain indexing fail; v1.0.0 lets
plain indexing fail but cannot apply the full preset. On v1.12.0, **raw query +
raw title inside the preset index** (my `raw` column) also passes, because the preset
applies index-wide. Nothing was fabricated: the `raw`/`key` table above is real
output; plain-indexing numbers are from separate real runs quoted verbatim. Spec
04 §1/§6 documents Turkish folding failure on engines *without* their own
normalization (e.g. SQLite `unicode61`, `remove_diacritics 2`; MariaDB collations),
and trkit guarantees cross-engine recall where the engine cannot — trkit's value on
modern Meilisearch is preset + `search_key`, not proof that plain fails here.

## Limits

- trkit recall measured on 16 docs / 7 ASCII queries; not a statistical benchmark.
- `prefixSearch: last` → `indexingTime` value adaptation (spec key `last` is not a
  Meilisearch value); `separatorToIndex` → `separatorTokens` rename. Engine still
  applies trkit's `stopWords`/`synonyms`/`typoTolerance`.
- Preset typoTolerance interacts with engine matching; raw column not a pure
  "plain indexing" measurement (preset applied index-wide) — see conflict above.
- CI uses `secrets.MEILI_MASTER_KEY` with a CI fallback; local run used
  `trkit-local-key`. Not run against GitHub-hosted runner here (no push); YAML validated.
