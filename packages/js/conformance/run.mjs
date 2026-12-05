#!/usr/bin/env node
// trkit conformance runner (JS port), docs/spec/06-conformance.md.
//
//   node conformance/run.mjs [--data <dir>] [--module <name>]... [--json] [--quiet]
//
// Exit 0: every case matched (or was xfail). 1: a real mismatch.
// 2: unreadable vectors, schema error or spec version mismatch.

import { readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual, inspect } from 'node:util';
import trkit from '../src/index.cjs';

const FUNCTIONS = {
  lower: (s) => trkit.lower(s),
  upper: (s) => trkit.upper(s),
  title: (s) => trkit.title(s),
  casefold: (s, o) => trkit.casefold(s, o),
  nfc: (s) => trkit.nfc(s),
  nfd: (s) => trkit.nfd(s),
  clean: (s, o) => trkit.clean(s, o),
  fold: (s, o) => trkit.fold(s, o),
  normalize: (s, o) => trkit.normalize(s, o),
  slug: (s, o) => trkit.slug(s, o),
  fix_mojibake: (s) => trkit.fixMojibake(s),
  suffix: (pair, o) => trkit.suffix(pair[0], pair[1], o),
  numwords: (n) => trkit.numwords(n),
  search_key: (s) => trkit.searchKey(s),
  stem_f5: (s) => trkit.stemF5(s),
  search_tokens: (s) => trkit.searchTokens(s),
  meilisearch_preset: () => trkit.meilisearchPreset(),
  tokenize: (s) => trkit.tokenize(s),
  stem: (s) => trkit.stem(s),
  deasciify: (s) => trkit.deasciify(s),
};

class VectorError extends Error {}

function parseArgs(argv) {
  const here = dirname(fileURLToPath(import.meta.url));
  const args = { data: resolve(here, '..', 'data'), modules: [], json: false, quiet: false };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--json') args.json = true;
    else if (arg === '--quiet') args.quiet = true;
    else if (arg === '--data' || arg === '--module') {
      const value = argv[i + 1];
      if (value === undefined) throw new VectorError(`${arg} needs a value`);
      i += 1;
      if (arg === '--data') args.data = resolve(value);
      else args.modules.push(value);
    } else throw new VectorError(`unknown argument ${arg}`);
  }
  return args;
}

function isDir(path) {
  try {
    return statSync(path).isDirectory();
  } catch {
    return false;
  }
}

function load(path) {
  let doc;
  try {
    doc = JSON.parse(readFileSync(path, 'utf8'));
  } catch (err) {
    throw new VectorError(`${path}: ${err.message}`);
  }
  for (const field of ['spec', 'unicode', 'module', 'cases']) {
    if (!doc || !(field in doc)) throw new VectorError(`${path}: missing '${field}'`);
  }
  if (doc.spec !== trkit.SPEC_VERSION) {
    throw new VectorError(`${path}: spec ${doc.spec} != port ${trkit.SPEC_VERSION}`);
  }
  if (!Array.isArray(doc.cases) || doc.cases.length === 0) {
    throw new VectorError(`${path}: 'cases' must be a non-empty list`);
  }
  return doc;
}

function runFile(path, name) {
  const doc = load(path);
  const mismatches = [];
  let passed = 0;
  let xfail = 0;

  doc.cases.forEach((c, i) => {
    const index = i + 1;
    const missing = ['fn', 'in', 'out'].filter((f) => !(f in c));
    if (missing.length) throw new VectorError(`${path}: case #${index} missing ${missing}`);
    const fn = FUNCTIONS[c.fn];
    if (!fn) throw new VectorError(`${path}: unknown fn '${c.fn}'`);

    let actual;
    try {
      actual = fn(c.in, c.opts || undefined);
    } catch (err) {
      actual = `${err.name}: ${err.message}`;
    }
    if (isDeepStrictEqual(actual, c.out)) passed += 1;
    else if (c.xfail) xfail += 1;
    else {
      mismatches.push({
        index,
        fn: c.fn,
        in: c.in,
        expected: c.out,
        actual,
        note: c.note || '',
      });
    }
  });

  return {
    module: doc.module,
    file: name,
    total: doc.cases.length,
    passed,
    failed: mismatches.length,
    xfail,
    mismatches,
  };
}

function main(argv) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (err) {
    console.error(err.message);
    return 2;
  }
  if (!isDir(args.data)) {
    console.error(`data directory not found: ${args.data}`);
    return 2;
  }

  const vectors = join(args.data, 'vectors');
  // suffix.corpus.json is repo-only (PLAN §10), not a conformance vector
  let names = isDir(vectors) ? readdirSync(vectors).filter((n) => n.endsWith('.json') && n !== 'suffix.corpus.json').sort() : [];
  if (args.modules.length) names = names.filter((n) => args.modules.includes(n.slice(0, -5)));
  if (!names.length) {
    console.error('no vector files selected');
    return 2;
  }

  const reports = [];
  try {
    for (const name of names) reports.push(runFile(join(vectors, name), name));
  } catch (err) {
    if (!(err instanceof VectorError)) throw err;
    console.error(err.message);
    return 2;
  }

  const failed = reports.reduce((n, r) => n + r.failed, 0);
  const total = reports.reduce((n, r) => n + r.total, 0);

  if (args.json) {
    const payload = {
      spec: trkit.SPEC_VERSION,
      unicode: trkit.UNICODE_VERSION,
      total,
      passed: total - failed,
      failed,
      xfail: reports.reduce((n, r) => n + r.xfail, 0),
      files: reports,
    };
    console.log(JSON.stringify(payload, null, 2));
  } else if (!args.quiet) {
    const show = (v) => inspect(v, { depth: 4, breakLength: Infinity });
    for (const r of reports) {
      let line = `${r.failed ? 'FAIL' : 'PASS'} ${r.file} ${r.passed}/${r.total}`;
      if (r.xfail) line += ` (+${r.xfail} xfail)`;
      if (r.failed) line += ` (${r.failed} mismatch)`;
      console.log(line);
      for (const m of r.mismatches.slice(0, 20)) {
        console.log(`  #${m.index}  ${m.fn}  in=${show(m.in)} expected=${show(m.expected)} got=${show(m.actual)}`);
      }
    }
  }
  return failed ? 1 : 0;
}

process.exitCode = main(process.argv.slice(2));
