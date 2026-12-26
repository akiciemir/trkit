use crate::case::lower;
use crate::chars::is_py_space;
use crate::unicode::{nfc, nfd};
use std::collections::HashMap;
use std::sync::OnceLock;

/// The Unicode normalisation applied first by [`clean`], [`slug`] and
/// [`normalize`]. NFKC/NFKD are not available: the embedded tables hold
/// canonical mappings only.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Form {
    /// Canonical composition.
    #[default]
    Nfc,
    /// Canonical decomposition.
    Nfd,
    /// Leave the input as it is.
    None,
}

/// Options of [`clean_with`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CleanOptions {
    /// Unicode normalisation to apply.
    pub form: Form,
    /// Collapse whitespace runs to one space.
    pub collapse_spaces: bool,
    /// Remove leading and trailing whitespace.
    pub trim: bool,
    /// Also remove bidi marks (U+200E, U+202A..U+202E, ...).
    pub directions: bool,
    /// Keep U+200C.
    pub keep_zwnj: bool,
}

impl Default for CleanOptions {
    fn default() -> Self {
        CleanOptions { form: Form::Nfc, collapse_spaces: true, trim: true, directions: false, keep_zwnj: false }
    }
}

/// Options of [`fold_with`] and [`casefold_with`].
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct FoldOptions {
    /// Also drop Latin combining marks (U+0300..U+036F) after NFD.
    pub diacritics: bool,
}

/// Options of [`slug_with`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SlugOptions {
    /// Options of the cleaning step.
    pub clean: CleanOptions,
    /// Separator; empty means `-`.
    pub sep: String,
    /// Extra characters kept as they are.
    pub keep: String,
    /// Cut at the last separator before this many code points; 0 means no limit.
    pub max_len: usize,
    /// Shorter results become `""`.
    pub min_len: usize,
}

impl Default for SlugOptions {
    fn default() -> Self {
        SlugOptions { clean: CleanOptions::default(), sep: "-".into(), keep: String::new(), max_len: 0, min_len: 0 }
    }
}

/// Options of [`normalize_with`].
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct NormalizeOptions {
    /// Options of the cleaning step.
    pub clean: CleanOptions,
    /// Run [`fix_mojibake`] first.
    pub mojibake: bool,
    /// Fold to ASCII at the end.
    pub fold: bool,
    /// Fold and drop Latin combining marks.
    pub strip_diacritics: bool,
}

fn apply_form(s: &str, f: Form) -> String {
    match f {
        Form::Nfc => nfc(s),
        Form::Nfd => nfd(s),
        Form::None => s.to_string(),
    }
}

fn is_clean_space(c: char) -> bool {
    matches!(c, '\u{a0}' | '\u{1680}' | '\u{202f}' | '\u{205f}' | '\u{3000}' | '\t' | '\n' | '\r' | '\u{b}' | '\u{c}')
        || ('\u{2000}'..='\u{200a}').contains(&c)
}

fn is_direction(c: char) -> bool {
    c == '\u{200e}'
        || c == '\u{200f}'
        || ('\u{202a}'..='\u{202e}').contains(&c)
        || ('\u{2066}'..='\u{2069}').contains(&c)
}

fn is_zero_width(c: char) -> bool {
    matches!(c, '\u{200b}' | '\u{200c}' | '\u{200d}' | '\u{feff}' | '\u{2060}')
}

fn punct(c: char) -> char {
    match c {
        '\u{2019}' | 'ʼ' | '\u{2018}' | '\u{b4}' | '`' => '\'',
        '\u{201c}' | '\u{201d}' => '"',
        '\u{2013}' | '\u{2014}' | '\u{2012}' | '\u{2212}' => '-',
        _ => c,
    }
}

/// [`clean_with`] with the default options.
pub fn clean(s: &str) -> String {
    clean_with(s, &CleanOptions::default())
}

/// Strips invisible characters, unifies apostrophes, quotes, dashes and
/// spaces, then collapses and trims whitespace.
pub fn clean_with(s: &str, o: &CleanOptions) -> String {
    if s.is_empty() {
        return String::new();
    }
    let kept: String = s
        .chars()
        .filter(|&c| {
            !((o.directions && is_direction(c))
                || (is_zero_width(c) && !(o.keep_zwnj && c == '\u{200c}'))
                || c == '\u{ad}')
        })
        .collect();
    // The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
    let mut s: String =
        apply_form(&kept, o.form).chars().map(|c| if is_clean_space(c) { ' ' } else { punct(c) }).collect();
    if o.collapse_spaces {
        s = s.split(is_py_space).filter(|w| !w.is_empty()).collect::<Vec<_>>().join(" ");
    }
    if o.trim {
        s = s.trim_matches(is_py_space).to_string();
    }
    s
}

fn fold_char(c: char) -> char {
    match c {
        'ç' => 'c',
        'ğ' => 'g',
        'ı' | 'î' => 'i',
        'ö' => 'o',
        'ş' => 's',
        'ü' | 'û' => 'u',
        'â' => 'a',
        'é' | 'è' => 'e',
        'ñ' => 'n',
        _ => c,
    }
}

/// [`fold_with`] with the default options.
pub fn fold(s: &str) -> String {
    fold_with(s, &FoldOptions::default())
}

/// Turkish lowercase, then Turkish letters folded to ASCII:
/// `fold(s) = fold_map(lower(nfc(s)))`. Unknown characters are kept.
pub fn fold_with(s: &str, o: &FoldOptions) -> String {
    let mut s = lower(s);
    if s.is_empty() {
        return s;
    }
    if o.diacritics {
        s = nfd(&s).chars().filter(|c| !('\u{300}'..'\u{370}').contains(c)).collect();
    }
    // folding can expose a composable pair (û + U+0301, o + U+0308), so fold
    // again until nothing changes; a changing pass always composes, so it ends
    let mut out = fold_pass(&s);
    loop {
        let again = fold_pass(&out);
        if again == out {
            return out;
        }
        out = again;
    }
}

fn fold_pass(s: &str) -> String {
    nfc(&s.chars().map(fold_char).collect::<String>())
}

/// The comparison key; identical to [`fold`].
pub fn casefold(s: &str) -> String {
    fold(s)
}

/// The comparison key; identical to [`fold_with`].
pub fn casefold_with(s: &str, o: &FoldOptions) -> String {
    fold_with(s, o)
}

/// [`slug_with`] with the default options.
pub fn slug(s: &str) -> String {
    slug_with(s, &SlugOptions::default())
}

/// A URL/ID-safe key: clean, fold, then every character outside `[a-z0-9]`
/// and `keep` becomes `sep`. Apostrophes are dropped, not separators:
/// `"İstanbul'da yağmur"` -> `"istanbulda-yagmur"`.
pub fn slug_with(s: &str, o: &SlugOptions) -> String {
    let s = fold(&clean_with(s, &o.clean));
    if s.is_empty() {
        return s;
    }
    let sep = if o.sep.is_empty() { "-" } else { o.sep.as_str() };
    let in_sep = |c: char| sep.contains(c);
    let mut b = String::with_capacity(s.len());
    let mut last_sep = false;
    for r in s.chars() {
        let kept = o.keep.contains(r);
        if r == '\'' && !kept {
            continue;
        }
        let mut one = [0u8; 4];
        let e: &str = if r.is_ascii_lowercase() || r.is_ascii_digit() || kept { r.encode_utf8(&mut one) } else { sep };
        // a kept character equal to the separator collapses like one
        if e == sep && last_sep {
            continue;
        }
        last_sep = e == sep;
        b.push_str(e);
    }
    let mut result = b.trim_matches(in_sep).to_string();
    if o.max_len > 0 && result.chars().count() > o.max_len {
        let mut head: String = result.chars().take(o.max_len).collect();
        if let Some(cut) = head.rfind(sep) {
            if cut > 0 {
                head.truncate(cut);
            }
        }
        result = head.trim_matches(in_sep).to_string();
    }
    if result.chars().count() < o.min_len {
        return String::new();
    }
    result
}

/// [`normalize_with`] with the default options.
pub fn normalize(s: &str) -> String {
    normalize_with(s, &NormalizeOptions::default())
}

/// The one-call pipeline: optional [`fix_mojibake`], [`clean_with`], then
/// optional [`fold_with`].
pub fn normalize_with(s: &str, o: &NormalizeOptions) -> String {
    if s.is_empty() {
        return String::new();
    }
    let mut s = if o.mojibake { fix_mojibake(s) } else { s.to_string() };
    s = clean_with(&s, &o.clean);
    if o.fold || o.strip_diacritics {
        s = fold_with(&s, &FoldOptions { diacritics: o.strip_diacritics });
    }
    s
}

const TURKISH_LATIN: &str = "ÐĞÝİÞŞðğýıþş";

const CP1252_HIGH: [u32; 32] = [
    0x20AC, 0, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0, 0x017D, 0, 0,
    0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0, 0x017E, 0x0178,
];

// Encoder for 0x80..0xFF of a single-byte charset; `high` overrides
// 0x80..0x9F, `turkish` swaps the six Latin-5 letters.
fn codepage(high: bool, turkish: bool, undefined: &[u8]) -> HashMap<char, u8> {
    let mut m = HashMap::with_capacity(128);
    for b in 0x80u32..=0xFF {
        let r = if high && b < 0xA0 { CP1252_HIGH[(b - 0x80) as usize] } else { b };
        if let Some(c) = char::from_u32(r).filter(|_| r != 0) {
            m.insert(c, b as u8);
        }
    }
    if turkish {
        let pairs: Vec<char> = TURKISH_LATIN.chars().collect();
        for p in pairs.chunks(2) {
            if let Some(b) = m.remove(&p[0]) {
                m.insert(p[1], b);
            }
        }
    }
    m.retain(|_, v| !undefined.contains(v));
    m
}

// Tried in this order: latin-1, cp1252, cp1254, iso-8859-9.
fn moji_encodings() -> &'static [HashMap<char, u8>; 4] {
    static CACHE: OnceLock<[HashMap<char, u8>; 4]> = OnceLock::new();
    CACHE.get_or_init(|| {
        [
            codepage(false, false, &[]),
            codepage(true, false, &[]),
            codepage(true, true, &[0x8E, 0x9E]),
            codepage(false, true, &[]),
        ]
    })
}

fn encode(s: &str, enc: &HashMap<char, u8>) -> Option<Vec<u8>> {
    s.chars().map(|c| if (c as u32) < 0x80 { Some(c as u8) } else { enc.get(&c).copied() }).collect()
}

fn moji_score(s: &str) -> usize {
    s.chars().filter(|&c| ('\u{80}'..='\u{9f}').contains(&c) || "ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö".contains(c)).count()
}

fn decodable(c: char) -> bool {
    (c as u32) < 0x80 || moji_encodings().iter().any(|e| e.contains_key(&c))
}

fn repair_segment(seg: &str) -> String {
    let mut best = seg.to_string();
    let mut best_score = moji_score(seg);
    for enc in moji_encodings() {
        let Some(raw) = encode(seg, enc) else { continue };
        let Ok(text) = String::from_utf8(raw) else { continue };
        let score = moji_score(&text);
        if score < best_score {
            best = text;
            best_score = score;
        }
    }
    best
}

fn repair_pass(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut seg = String::new();
    for c in s.chars() {
        if decodable(c) {
            seg.push(c);
            continue;
        }
        if !seg.is_empty() {
            out.push_str(&repair_segment(&seg));
            seg.clear();
        }
        out.push(c);
    }
    if !seg.is_empty() {
        out.push_str(&repair_segment(&seg));
    }
    out
}

/// Undoes UTF-8 text that was decoded as latin-1, cp1252, cp1254 or
/// iso-8859-9. A repair is kept only when the mojibake score strictly drops,
/// so the function is idempotent.
pub fn fix_mojibake(s: &str) -> String {
    let mut s = s.to_string();
    for _ in 0..2 {
        if s.is_empty() {
            break;
        }
        let c = repair_pass(&s);
        if c == s {
            break;
        }
        s = c;
    }
    s
}
