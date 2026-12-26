use crate::json::Json;
use std::collections::HashMap;
use std::sync::OnceLock;

const MAX_DATA_BYTES: usize = 2 * 1024 * 1024;
const MAX_KEYS: usize = 100_000;

pub(crate) const EXCEPTIONS_JSON: &str = include_str!("../data/json/exceptions.json");
const ABBREVIATIONS_JSON: &str = include_str!("../data/json/abbreviations.json");
const LETTERS_JSON: &str = include_str!("../data/json/letters.json");
const STOPWORDS_JSON: &str = include_str!("../data/json/stopwords.tr.json");
pub(crate) const DEASCIIFY_JSON: &str = include_str!("../data/json/deasciify.json");
pub(crate) const NFC_JSON: &str = include_str!("../data/unicode/nfc.json");
const MANIFEST_JSON: &str = include_str!("../data/MANIFEST.json");

pub(crate) fn parse(name: &str, text: &str) -> Json {
    Json::parse(text).unwrap_or_else(|e| panic!("trkit: {name}: {e}"))
}

fn load_table(name: &str, text: &str) -> Json {
    if text.len() > MAX_DATA_BYTES {
        panic!("trkit: {name} exceeds {MAX_DATA_BYTES} bytes ({})", text.len());
    }
    let doc = parse(name, text);
    if doc.get("schema").is_none() {
        panic!("trkit: {name}: missing 'schema' field (version mismatch)");
    }
    let keys: usize = doc
        .as_obj()
        .map(|m| {
            m.values()
                .map(|v| match v {
                    Json::Obj(o) => o.len(),
                    Json::Arr(a) => a.len(),
                    _ => 0,
                })
                .sum()
        })
        .unwrap_or(0);
    if keys > MAX_KEYS {
        panic!("trkit: {name}: {keys} keys exceeds the {MAX_KEYS} limit");
    }
    doc
}

fn str_map(v: Option<&Json>) -> HashMap<String, String> {
    v.and_then(Json::as_obj)
        .map(|m| m.iter().filter_map(|(k, v)| v.as_str().map(|s| (k.clone(), s.to_string()))).collect())
        .unwrap_or_default()
}

fn list_map(v: Option<&Json>) -> HashMap<String, Vec<String>> {
    v.and_then(Json::as_obj)
        .map(|m| m.iter().map(|(k, v)| (k.clone(), str_list(Some(v)))).collect())
        .unwrap_or_default()
}

fn str_list(v: Option<&Json>) -> Vec<String> {
    v.and_then(Json::as_arr)
        .map(|a| a.iter().filter_map(|x| x.as_str().map(str::to_string)).collect())
        .unwrap_or_default()
}

/// `data/exceptions.toml`: dictionary words that override the suffix rules,
/// plus the smaller rule tables.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct ExceptionTable {
    /// Word to suffix kind to the full form.
    pub words: HashMap<String, HashMap<String, String>>,
    /// Root to the kinds that keep its final consonant.
    pub softening_exempt: HashMap<String, Vec<String>>,
    /// Root to the kinds that take no buffer consonant.
    pub no_buffer: HashMap<String, Vec<String>>,
    /// Plural forms of roots with a doubled final consonant.
    pub double_final: HashMap<String, String>,
    /// Input spellings replaced before suffixing.
    pub repair: HashMap<String, String>,
}

fn fresh_exceptions() -> ExceptionTable {
    let doc = load_table("exceptions.json", EXCEPTIONS_JSON);
    ExceptionTable {
        words: doc
            .get("words")
            .and_then(Json::as_obj)
            .map(|m| m.iter().map(|(k, v)| (k.clone(), str_map(Some(v)))).collect())
            .unwrap_or_default(),
        softening_exempt: list_map(doc.get("softening_exempt")),
        no_buffer: list_map(doc.get("no_buffer")),
        double_final: str_map(doc.get("double_final")),
        repair: str_map(doc.get("repair")),
    }
}

pub(crate) fn exceptions_cache() -> &'static ExceptionTable {
    static CACHE: OnceLock<ExceptionTable> = OnceLock::new();
    CACHE.get_or_init(fresh_exceptions)
}

/// A fresh copy of the packaged exception table.
pub fn exceptions() -> ExceptionTable {
    exceptions_cache().clone()
}

/// The packaged table with `overrides` merged in section by section.
/// The table used by [`crate::suffix`] is not changed.
pub fn load_exceptions(overrides: &ExceptionTable) -> ExceptionTable {
    let mut t = exceptions();
    t.words.extend(overrides.words.clone());
    t.softening_exempt.extend(overrides.softening_exempt.clone());
    t.no_buffer.extend(overrides.no_buffer.clone());
    t.double_final.extend(overrides.double_final.clone());
    t.repair.extend(overrides.repair.clone());
    t
}

#[derive(Clone, Default)]
pub(crate) struct AbbrEntry {
    pub reading: String,
    pub suffix: String,
}

pub(crate) fn abbr_cache() -> &'static HashMap<String, AbbrEntry> {
    static CACHE: OnceLock<HashMap<String, AbbrEntry>> = OnceLock::new();
    CACHE.get_or_init(|| {
        let doc = load_table("abbreviations.json", ABBREVIATIONS_JSON);
        doc.get("abbr")
            .and_then(Json::as_obj)
            .map(|m| {
                m.iter()
                    .map(|(k, v)| {
                        let e = match v {
                            Json::Str(s) => AbbrEntry { reading: s.clone(), suffix: String::new() },
                            _ => AbbrEntry {
                                reading: v.get("reading").and_then(Json::as_str).unwrap_or("").into(),
                                suffix: v.get("suffix").and_then(Json::as_str).unwrap_or("").into(),
                            },
                        };
                        (k.clone(), e)
                    })
                    .collect()
            })
            .unwrap_or_default()
    })
}

pub(crate) fn letters_cache() -> &'static HashMap<String, String> {
    static CACHE: OnceLock<HashMap<String, String>> = OnceLock::new();
    CACHE.get_or_init(|| str_map(load_table("letters.json", LETTERS_JSON).get("letter")))
}

fn stopwords_cache() -> &'static Vec<String> {
    static CACHE: OnceLock<Vec<String>> = OnceLock::new();
    CACHE.get_or_init(|| str_list(load_table("stopwords.tr.json", STOPWORDS_JSON).get("list")))
}

/// Known abbreviation readings, e.g. `TBMM` -> `"te be me me"`.
pub fn abbreviations() -> HashMap<String, String> {
    abbr_cache().iter().map(|(k, v)| (k.clone(), v.reading.clone())).collect()
}

/// Turkish letter names, e.g. `Ç` -> `"çe"`.
pub fn letters() -> HashMap<String, String> {
    letters_cache().clone()
}

/// The search stopwords, stored already folded to ASCII.
pub fn stopwords() -> Vec<String> {
    stopwords_cache().clone()
}

/// One entry of [`Manifest::files`].
#[derive(Clone, Debug, PartialEq)]
pub struct ManifestFile {
    /// Path of the file.
    pub path: String,
    /// Hex digest of the file.
    pub sha256: String,
    /// File size in bytes.
    pub bytes: u64,
}

/// `data/MANIFEST.json`: the sha256 pin of every TOML source.
#[derive(Clone, Debug, PartialEq)]
pub struct Manifest {
    /// Specification version.
    pub spec: String,
    /// Unicode version.
    pub unicode: String,
    /// Generation stamp.
    pub generated: String,
    /// One entry per pinned file.
    pub files: Vec<ManifestFile>,
}

/// The packaged `MANIFEST.json`.
pub fn data_manifest() -> Manifest {
    let doc = parse("MANIFEST.json", MANIFEST_JSON);
    let s = |k: &str| doc.get(k).and_then(Json::as_str).unwrap_or("").to_string();
    Manifest {
        spec: s("spec"),
        unicode: s("unicode"),
        generated: s("generated"),
        files: doc
            .get("files")
            .and_then(Json::as_arr)
            .map(|a| {
                a.iter()
                    .map(|f| ManifestFile {
                        path: f.get("path").and_then(Json::as_str).unwrap_or("").into(),
                        sha256: f.get("sha256").and_then(Json::as_str).unwrap_or("").into(),
                        bytes: f.get("bytes").and_then(Json::as_f64).unwrap_or(0.0) as u64,
                    })
                    .collect()
            })
            .unwrap_or_default(),
    }
}
