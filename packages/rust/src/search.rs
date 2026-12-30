use crate::case::lower;
use crate::chars::{is_apostrophe, is_letter, is_number};
use crate::data::stopwords;
use crate::json::write_str;
use crate::normalize::fold;
use crate::unicode::nfc;

/// The one key index and query must share: `fold(lower(nfc(t)))`. The output
/// is ASCII lowercase; apostrophes are kept.
pub fn search_key(t: &str) -> String {
    if t.is_empty() {
        return String::new();
    }
    fold(&lower(&nfc(t)))
}

/// The first five code points of [`search_key`]: a cheap baseline, not a stemmer.
pub fn stem_f5(t: &str) -> String {
    search_key(t).chars().take(5).collect()
}

/// One [`search_tokens`] result.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SearchToken {
    /// The token as written.
    pub display: String,
    /// [`search_key`] of the token.
    pub key: String,
    /// [`stem_f5`] of the token.
    pub stem: String,
}

/// Splits text on every character that is not a letter, a number or an
/// apostrophe. Apostrophes at token edges are trimmed; tokens shorter than
/// two code points are dropped.
pub fn search_tokens(text: &str) -> Vec<SearchToken> {
    let mut tokens = Vec::new();
    let mut emit = |cur: &str| {
        let display = cur.trim_matches(is_apostrophe);
        if display.chars().count() <= 1 {
            return;
        }
        let key = search_key(display);
        let stem = stem_f5(&key);
        tokens.push(SearchToken { display: display.to_string(), key, stem });
    };
    let mut cur = String::new();
    for c in nfc(text).chars() {
        if is_letter(c) || is_number(c) || is_apostrophe(c) {
            cur.push(c);
        } else if !cur.is_empty() {
            emit(&cur);
            cur.clear();
        }
    }
    if !cur.is_empty() {
        emit(&cur);
    }
    tokens
}

/// Settings ready to merge into a Meilisearch index configuration
/// (spec 04 section 5), as a JSON object.
pub fn meilisearch_preset() -> String {
    let mut stop = String::from("[");
    for (i, w) in stopwords().iter().enumerate() {
        if i > 0 {
            stop.push(',');
        }
        write_str(&mut stop, w);
    }
    stop.push(']');
    format!(
        concat!(
            r#"{{"stopWords":{},"synonyms":{{"tv":["televizyon"],"telefon":["cep","gsm"]}},"#,
            r#""typoTolerance":{{"enabled":true,"minWordSizeForTypos":{{"oneTypo":5,"twoTypos":9}},"#,
            r#""disableOnWords":["türkiye","istanbul"]}},"separatorToIndex":["'","-"],"prefixSearch":"last"}}"#
        ),
        stop
    )
}
