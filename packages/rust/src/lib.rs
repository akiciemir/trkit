//! Turkish text tools: casing, normalisation, noun suffixes, numbers, search
//! keys, tokenizing, stemming and deasciifying. Same specification and test
//! vectors as the Python, Go, JavaScript, PHP and Java ports.

mod case;
mod chars;
mod data;
mod deasciify;
#[allow(dead_code)]
mod json;
mod normalize;
mod numbers;
mod search;
#[rustfmt::skip]
mod snowball;
mod stem;
mod suffix;
mod tokenize;
#[rustfmt::skip]
mod ucd;
mod unicode;

pub use case::{lower, title, upper};
pub use data::{
    abbreviations, data_manifest, exceptions, letters, load_exceptions, stopwords, ExceptionTable, Manifest,
    ManifestFile,
};
pub use deasciify::deasciify;
pub use normalize::{
    casefold, casefold_with, clean, clean_with, fix_mojibake, fold, fold_with, normalize, normalize_with, slug,
    slug_with, CleanOptions, FoldOptions, Form, NormalizeOptions, SlugOptions,
};
pub use numbers::{numwords, numwords_str, MAX_NUMBER};
pub use search::{meilisearch_preset, search_key, search_tokens, stem_f5, SearchToken};
pub use stem::stem;
pub use suffix::{suffix, suffix_with, SuffixKind, SuffixOptions};
pub use tokenize::{tokenize, Token, TokenKind};
pub use unicode::{nfc, nfd};

/// The error returned for an unknown suffix kind or an out-of-range number.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Error(pub(crate) String);

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for Error {}

/// The trkit specification version this crate implements.
pub const SPEC_VERSION: &str = "1.0.0";

/// The trkit specification version this crate implements.
pub fn spec_version() -> &'static str {
    SPEC_VERSION
}

/// The Unicode version of the embedded tables.
pub fn unicode_version() -> &'static str {
    &unicode::tables().version
}
