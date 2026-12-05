//! Runs the shared trkit vectors against the Rust port.
//!
//!     cargo run --example conformance -- [--data dir] [--module name] [--json] [--quiet]
//!
//! Without --data the vectors packaged with the crate are used. Exit codes
//! (spec 06 section 3): 0 all records matched or were xfail, 1 at least one
//! real mismatch, 2 a vector file could not be read or failed validation.

#[path = "../src/json.rs"]
#[allow(dead_code)]
mod json;

use json::Json;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use trkit::{CleanOptions, FoldOptions, Form, NormalizeOptions, SlugOptions, SuffixOptions};

const OPTION_KEYS: [&str; 14] = [
    "form",
    "collapse_spaces",
    "trim",
    "directions",
    "keep_zwnj",
    "diacritics",
    "sep",
    "keep",
    "max_len",
    "min_len",
    "mojibake",
    "fold",
    "strip_diacritics",
    "apostrophe",
];

struct Opts<'a>(Option<&'a BTreeMap<String, Json>>);

impl Opts<'_> {
    fn get(&self, k: &str) -> Option<&Json> {
        self.0.and_then(|m| m.get(k))
    }
    fn flag(&self, k: &str, default: bool) -> bool {
        match self.get(k) {
            Some(Json::Bool(b)) => *b,
            _ => default,
        }
    }
    fn text(&self, k: &str) -> String {
        self.get(k).and_then(Json::as_str).unwrap_or("").to_string()
    }
    fn num(&self, k: &str) -> usize {
        self.get(k).and_then(Json::as_f64).unwrap_or(0.0) as usize
    }
    fn clean(&self) -> Result<CleanOptions, String> {
        let form = match self.get("form") {
            None => Form::Nfc,
            Some(Json::Null) => Form::None,
            Some(Json::Str(s)) if s == "NFC" => Form::Nfc,
            Some(Json::Str(s)) if s == "NFD" => Form::Nfd,
            Some(v) => return Err(format!("form {} is not supported by the Rust port", v.dump())),
        };
        Ok(CleanOptions {
            form,
            collapse_spaces: self.flag("collapse_spaces", true),
            trim: self.flag("trim", true),
            directions: self.flag("directions", false),
            keep_zwnj: self.flag("keep_zwnj", false),
        })
    }
}

fn s(v: String) -> Json {
    Json::Str(v)
}

fn call(f: &str, input: &Json, o: &Opts) -> Result<Json, String> {
    let text = || input.as_str().ok_or_else(|| "input must be a string".to_string());
    let fold = || FoldOptions { diacritics: o.flag("diacritics", false) };
    Ok(match f {
        "lower" => s(trkit::lower(text()?)),
        "upper" => s(trkit::upper(text()?)),
        "title" => s(trkit::title(text()?)),
        "nfc" => s(trkit::nfc(text()?)),
        "nfd" => s(trkit::nfd(text()?)),
        "fix_mojibake" => s(trkit::fix_mojibake(text()?)),
        "search_key" => s(trkit::search_key(text()?)),
        "stem_f5" => s(trkit::stem_f5(text()?)),
        "stem" => s(trkit::stem(text()?)),
        "deasciify" => s(trkit::deasciify(text()?)),
        "casefold" => s(trkit::casefold_with(text()?, &fold())),
        "fold" => s(trkit::fold_with(text()?, &fold())),
        "clean" => s(trkit::clean_with(text()?, &o.clean()?)),
        "normalize" => s(trkit::normalize_with(
            text()?,
            &NormalizeOptions {
                clean: o.clean()?,
                mojibake: o.flag("mojibake", false),
                fold: o.flag("fold", false),
                strip_diacritics: o.flag("strip_diacritics", false),
            },
        )),
        "slug" => s(trkit::slug_with(
            text()?,
            &SlugOptions {
                clean: o.clean()?,
                sep: o.text("sep"),
                keep: o.text("keep"),
                max_len: o.num("max_len"),
                min_len: o.num("min_len"),
            },
        )),
        "suffix" => {
            let pair = input.as_arr().filter(|a| a.len() == 2);
            let (word, kind) = match pair.map(|a| (a[0].as_str(), a[1].as_str())) {
                Some((Some(w), Some(k))) => (w, k),
                _ => return Err("suffix input must be [word, kind]".into()),
            };
            let opts = SuffixOptions { apostrophe: o.flag("apostrophe", true) };
            s(trkit::suffix_with(word, kind, &opts).map_err(|e| e.to_string())?)
        }
        "numwords" => {
            let n = match input {
                Json::Num(n) => *n as i64,
                // a string is read as its whole part, like the reference port
                Json::Str(v) => {
                    let head = v.trim().trim_start_matches(['+', '-']);
                    let head = head.split(',').next().unwrap_or("").split('.').next().unwrap_or("");
                    head.parse::<i64>().map_err(|e| e.to_string())?
                }
                _ => return Err("numwords input must be a number or string".into()),
            };
            s(trkit::numwords(n).map_err(|e| e.to_string())?)
        }
        "search_tokens" => Json::Arr(
            trkit::search_tokens(text()?)
                .into_iter()
                .map(|t| Json::Arr(vec![s(t.display), s(t.key), s(t.stem)]))
                .collect(),
        ),
        "meilisearch_preset" => Json::parse(&trkit::meilisearch_preset())?,
        "tokenize" => Json::Arr(
            trkit::tokenize(text()?)
                .into_iter()
                .map(|t| {
                    Json::Arr(vec![
                        s(t.text),
                        Json::Num(t.start as f64),
                        Json::Num(t.end as f64),
                        s(t.kind.as_str().into()),
                    ])
                })
                .collect(),
        ),
        _ => return Err(format!("unknown fn {f:?}")),
    })
}

struct Mismatch {
    index: usize,
    func: String,
    input: Json,
    expected: Json,
    actual: Json,
    note: String,
}

struct Report {
    module: String,
    file: String,
    total: usize,
    passed: usize,
    xfail: usize,
    mismatches: Vec<Mismatch>,
}

const KNOWN_FNS: [&str; 20] = [
    "lower",
    "upper",
    "title",
    "nfc",
    "nfd",
    "fix_mojibake",
    "search_key",
    "stem_f5",
    "stem",
    "deasciify",
    "casefold",
    "fold",
    "clean",
    "normalize",
    "slug",
    "suffix",
    "numwords",
    "search_tokens",
    "meilisearch_preset",
    "tokenize",
];

fn run_file(path: &Path) -> Result<Report, String> {
    let name = path.display();
    let text = std::fs::read_to_string(path).map_err(|e| format!("{name}: {e}"))?;
    let doc = Json::parse(&text).map_err(|e| format!("{name}: {e}"))?;
    let field = |k: &str| doc.get(k).and_then(Json::as_str);
    let (Some(spec), Some(_), Some(module), Some(cases)) =
        (field("spec"), field("unicode"), field("module"), doc.get("cases").and_then(Json::as_arr))
    else {
        return Err(format!("{name}: missing spec, unicode, module or cases"));
    };
    if spec != trkit::spec_version() {
        return Err(format!("{name}: spec {spec} != port {}", trkit::spec_version()));
    }
    if cases.is_empty() {
        return Err(format!("{name}: 'cases' must be a non-empty list"));
    }
    let file = path.file_name().map(|f| f.to_string_lossy().into_owned()).unwrap_or_default();
    let mut r = Report { module: module.into(), file, total: cases.len(), passed: 0, xfail: 0, mismatches: vec![] };
    for (i, c) in cases.iter().enumerate() {
        let index = i + 1;
        let (Some(func), Some(input), Some(expected)) = (c.get("fn").and_then(Json::as_str), c.get("in"), c.get("out"))
        else {
            return Err(format!("{name}: case #{index} missing fn, in or out"));
        };
        if !KNOWN_FNS.contains(&func) {
            return Err(format!("{name}: unknown fn {func:?}"));
        }
        let opts = match c.get("opts") {
            None | Some(Json::Null) => None,
            Some(Json::Obj(m)) => {
                if let Some(k) = m.keys().find(|k| !OPTION_KEYS.contains(&k.as_str())) {
                    return Err(format!("{name}: case #{index} opts: unknown field {k:?}"));
                }
                Some(m)
            }
            Some(_) => return Err(format!("{name}: case #{index} opts must be an object")),
        };
        let actual = match call(func, input, &Opts(opts)) {
            Ok(v) => v,
            Err(e) => Json::Str(format!("error: {e}")),
        };
        if &actual == expected {
            r.passed += 1;
        } else if matches!(c.get("xfail"), Some(Json::Bool(true))) {
            r.xfail += 1;
        } else {
            r.mismatches.push(Mismatch {
                index,
                func: func.into(),
                input: input.clone(),
                expected: expected.clone(),
                actual,
                note: c.get("note").and_then(Json::as_str).unwrap_or("").into(),
            });
        }
    }
    Ok(r)
}

fn report_json(reports: &[Report], total: usize, failed: usize, xfail: usize) -> String {
    let num = |n: usize| Json::Num(n as f64);
    let files = reports
        .iter()
        .map(|r| {
            let mismatches = r
                .mismatches
                .iter()
                .map(|m| {
                    Json::Obj(BTreeMap::from([
                        ("index".into(), num(m.index)),
                        ("fn".into(), s(m.func.clone())),
                        ("in".into(), m.input.clone()),
                        ("expected".into(), m.expected.clone()),
                        ("actual".into(), m.actual.clone()),
                        ("note".into(), s(m.note.clone())),
                    ]))
                })
                .collect();
            Json::Obj(BTreeMap::from([
                ("module".into(), s(r.module.clone())),
                ("file".into(), s(r.file.clone())),
                ("total".into(), num(r.total)),
                ("passed".into(), num(r.passed)),
                ("failed".into(), num(r.mismatches.len())),
                ("xfail".into(), num(r.xfail)),
                ("mismatches".into(), Json::Arr(mismatches)),
            ]))
        })
        .collect();
    Json::Obj(BTreeMap::from([
        ("spec".into(), s(trkit::spec_version().into())),
        ("unicode".into(), s(trkit::unicode_version().into())),
        ("total".into(), num(total)),
        ("passed".into(), num(total - failed)),
        ("failed".into(), num(failed)),
        ("xfail".into(), num(xfail)),
        ("files".into(), Json::Arr(files)),
    ]))
    .dump()
}

fn main() -> ExitCode {
    let mut data = PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/data"));
    let (mut modules, mut as_json, mut quiet) = (Vec::new(), false, false);
    let mut args = std::env::args().skip(1);
    while let Some(a) = args.next() {
        match a.as_str() {
            "--data" => data = args.next().map(PathBuf::from).unwrap_or_default(),
            "--module" => modules.extend(args.next()),
            "--json" => as_json = true,
            "--quiet" => quiet = true,
            _ => {
                eprintln!("unknown argument: {a}");
                return ExitCode::from(2);
            }
        }
    }
    if !data.is_dir() {
        eprintln!("data directory not found: {}", data.display());
        return ExitCode::from(2);
    }
    let mut names: Vec<PathBuf> = std::fs::read_dir(data.join("vectors"))
        .map(|d| d.filter_map(|e| e.ok().map(|e| e.path())).collect())
        .unwrap_or_default();
    // suffix.corpus.json is repo-only (PLAN section 10), not a conformance vector
    names.retain(|p| {
        let file = p.file_name().and_then(|f| f.to_str()).unwrap_or("");
        let stem = file.strip_suffix(".json");
        stem.is_some()
            && file != "suffix.corpus.json"
            && (modules.is_empty() || modules.iter().any(|m| Some(m.as_str()) == stem))
    });
    names.sort();
    if names.is_empty() {
        eprintln!("no vector files selected");
        return ExitCode::from(2);
    }
    let mut reports = Vec::new();
    for n in &names {
        match run_file(n) {
            Ok(r) => reports.push(r),
            Err(e) => {
                eprintln!("{e}");
                return ExitCode::from(2);
            }
        }
    }
    let total: usize = reports.iter().map(|r| r.total).sum();
    let failed: usize = reports.iter().map(|r| r.mismatches.len()).sum();
    let xfail: usize = reports.iter().map(|r| r.xfail).sum();
    if as_json {
        println!("{}", report_json(&reports, total, failed, xfail));
    } else if !quiet {
        for r in &reports {
            let mut line = format!(
                "{} {} {}/{}",
                if r.mismatches.is_empty() { "PASS" } else { "FAIL" },
                r.file,
                r.passed,
                r.total
            );
            if r.xfail > 0 {
                line += &format!(" ({} xfail)", r.xfail);
            }
            if !r.mismatches.is_empty() {
                line += &format!(" ({} mismatch)", r.mismatches.len());
            }
            println!("{line}");
            for m in r.mismatches.iter().take(20) {
                println!(
                    "  #{}  {}  in={} expected={} got={}",
                    m.index,
                    m.func,
                    m.input.dump(),
                    m.expected.dump(),
                    m.actual.dump()
                );
            }
        }
    }
    ExitCode::from(if failed > 0 { 1 } else { 0 })
}
