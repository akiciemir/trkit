use crate::case::{lower, upper};
use crate::chars::{is_nd, is_py_space};
use crate::data::{abbr_cache, exceptions_cache, letters_cache, ExceptionTable};
use crate::normalize::fold;
use crate::numbers::{numwords, MAX_NUMBER};
use crate::Error;

/// A Turkish noun suffix (spec 03 section 2).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum SuffixKind {
    Nominative,
    Genitive,
    Dative,
    Ablative,
    Locative,
    Equative,
    Instrumental,
    Accusative,
    Plural,
    Diminutive,
}

const KINDS: [(SuffixKind, &str, &[&str]); 10] = [
    (SuffixKind::Nominative, "nom", &["nominal", "isim"]),
    (SuffixKind::Genitive, "gen", &["genitive", "ilgi", "genel"]),
    (SuffixKind::Dative, "dat", &["dative", "yönelme", "hedef"]),
    (SuffixKind::Ablative, "abl", &["ablative", "ayrilma", "çıkma"]),
    (SuffixKind::Locative, "loc", &["locative", "bulunma"]),
    (SuffixKind::Equative, "eq", &["equative", "esitlik"]),
    (SuffixKind::Instrumental, "ins", &["instrumental", "arac"]),
    (SuffixKind::Accusative, "acc", &["accusative", "belirtme", "iyelik"]),
    (SuffixKind::Plural, "plur", &["plural", "cogul", "çoğul"]),
    (SuffixKind::Diminutive, "dim", &[]),
];

impl SuffixKind {
    /// The canonical short name (`"acc"`, `"plur"`, ...).
    pub fn as_str(self) -> &'static str {
        KINDS.iter().find(|k| k.0 == self).map(|k| k.1).unwrap_or("")
    }

    /// Maps a canonical name or an alias to its kind. An unknown name is an
    /// error; nothing is guessed.
    pub fn parse(name: &str) -> Result<SuffixKind, Error> {
        KINDS.iter().find(|k| k.1 == name || k.2.contains(&name)).map(|k| k.0).ok_or_else(|| {
            Error(format!(
                "trkit: unknown suffix kind {name:?}; expected one of abl, acc, dat, dim, eq, gen, ins, loc, nom, plur"
            ))
        })
    }
}

impl std::str::FromStr for SuffixKind {
    type Err = Error;
    fn from_str(s: &str) -> Result<Self, Error> {
        SuffixKind::parse(s)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SuffixOptions {
    /// Write the apostrophe after proper nouns and numbers; `false` for URLs,
    /// labels and slugs.
    pub apostrophe: bool,
}

impl Default for SuffixOptions {
    fn default() -> Self {
        SuffixOptions { apostrophe: true }
    }
}

const VOWELS: &str = "aeıioöuüâîû";
const FRONT_VOWELS: &str = "eiöüî";
const HARD_CONSONANTS: &str = "fstkçşhp";

// The I of -(n)In and -I: the root's last vowel with a/e raised.
fn i_by_vowel(v: char) -> Option<&'static str> {
    Some(match v {
        'a' | 'ı' | 'â' => "ı",
        'e' | 'i' | 'î' => "i",
        'o' | 'u' | 'û' => "u",
        'ö' | 'ü' => "ü",
        _ => return None,
    })
}

fn softening(c: char) -> Option<char> {
    match c {
        'p' => Some('b'),
        'ç' => Some('c'),
        'k' => Some('ğ'),
        _ => None,
    }
}

fn last_char(s: &str) -> Option<char> {
    s.chars().next_back()
}

fn first_is_upper(s: &str) -> bool {
    s.chars().next().is_some_and(char::is_uppercase)
}

fn last_vowel(s: &str) -> Option<char> {
    s.chars().rev().find(|&c| VOWELS.contains(c))
}

fn restore_case(form: String, original: &str) -> String {
    if !form.is_empty() && first_is_upper(original) {
        let mut it = form.chars();
        let head = it.next().map(|c| upper(&c.to_string())).unwrap_or_default();
        return head + it.as_str();
    }
    form
}

/// [`suffix_with`] with the default options.
pub fn suffix(word: &str, kind: &str) -> Result<String, Error> {
    suffix_with(word, kind, &SuffixOptions::default())
}

/// Attaches a noun suffix: `suffix("kitap", "acc")` is `"kitabı"`,
/// `suffix("İstanbul", "acc")` is `"İstanbul'u"`. `kind` may be any name
/// [`SuffixKind::parse`] accepts. Only an unknown kind or a number beyond
/// [`MAX_NUMBER`] is an error.
pub fn suffix_with(word: &str, kind: &str, o: &SuffixOptions) -> Result<String, Error> {
    let kind = SuffixKind::parse(kind)?;
    let apostrophe = o.apostrophe;
    let mut word = word.trim_matches(is_py_space).to_string();
    if word.is_empty() {
        return Ok(String::new());
    }
    let t = exceptions_cache();
    if let Some(r) = t.repair.get(&word) {
        word = r.clone();
    }
    let original = word.as_str();
    let base = lower(original);
    if base.is_empty() {
        return Ok(String::new());
    }
    let n = match_number(&base);
    if n > 0 {
        return number_path(original, &base[..n], &word[n..], kind, apostrophe, t);
    }
    if let Some((reading, over)) = reading_of(original) {
        return Ok(acronym_path(original, &reading, &over, kind, apostrophe, t));
    }
    let entry = t.words.get(&base).or_else(|| t.words.get(&fold(&base)));
    if let Some(form) = entry.and_then(|e| e.get(kind.as_str())) {
        return Ok(restore_case(form.clone(), original));
    }
    Ok(restore_case(rule(&base, original, kind, apostrophe, t), original))
}

fn rule(base: &str, original: &str, kind: SuffixKind, apostrophe: bool, t: &ExceptionTable) -> String {
    let Some(vowel) = last_vowel(base) else {
        return base.to_string();
    };
    let front = FRONT_VOWELS.contains(vowel);
    let a = if front { "e" } else { "a" };
    let last = last_char(base).unwrap_or(' ');
    let ends_vowel = VOWELS.contains(last);
    let absorb = vowel == 'ö' || vowel == 'ü';
    let mark = if apostrophe && first_is_upper(original) { "'" } else { "" };

    match kind {
        SuffixKind::Diminutive => {
            let entry = t.words.get(base).or_else(|| t.words.get(&fold(base)));
            let acc = match entry.and_then(|e| e.get("acc")) {
                Some(a) => a.clone(),
                None => rule(base, original, SuffixKind::Accusative, apostrophe, t),
            };
            return rule(&lower(&acc), &acc, SuffixKind::Plural, apostrophe, t);
        }
        SuffixKind::Nominative => return base.to_string(),
        SuffixKind::Plural => {
            if let Some(d) = t.double_final.get(base).filter(|d| !d.is_empty()) {
                return restore_case(d.clone(), original);
            }
            return format!("{base}{mark}l{a}r");
        }
        SuffixKind::Equative | SuffixKind::Instrumental => return format!("{base}{mark}l{a}"),
        SuffixKind::Ablative | SuffixKind::Locative => {
            let d = if HARD_CONSONANTS.contains(last) { "t" } else { "d" };
            if kind == SuffixKind::Ablative {
                return format!("{base}{mark}{d}{a}n");
            }
            return format!("{base}{mark}{d}{a}");
        }
        _ => {}
    }

    // gen / dat / acc: the buffer appears only after a vowel-final root
    let buffer = if !absorb && ends_vowel {
        match kind {
            SuffixKind::Genitive => "n",
            SuffixKind::Dative => "y",
            _ => "s",
        }
    } else {
        ""
    };
    let mut stem = base.to_string();
    let exempt = t.softening_exempt.get(base).is_some_and(|l| l.iter().any(|k| k == kind.as_str()));
    if !ends_vowel && !exempt {
        if let Some(s) = softening(last) {
            stem.pop();
            stem.push(s);
        }
    }
    let i = i_by_vowel(vowel).unwrap_or(if front { "i" } else { "ı" });
    match kind {
        SuffixKind::Genitive => format!("{stem}{mark}{buffer}{i}n"),
        SuffixKind::Dative => format!("{stem}{mark}{buffer}{a}"),
        _ => format!("{stem}{mark}{buffer}{i}"),
    }
}

// Byte length of a leading [+-]?\d+([.,]\d+)* match.
fn match_number(s: &str) -> usize {
    let b = s.as_bytes();
    let mut i = 0;
    if i < b.len() && (b[i] == b'+' || b[i] == b'-') {
        i += 1;
    }
    let mut j = skip_digits(s, i);
    if j == i {
        return 0;
    }
    i = j;
    while i < b.len() && (b[i] == b'.' || b[i] == b',') {
        j = skip_digits(s, i + 1);
        if j == i + 1 {
            break;
        }
        i = j;
    }
    i
}

fn skip_digits(s: &str, mut i: usize) -> usize {
    for c in s[i..].chars() {
        if !is_nd(c) {
            break;
        }
        i += c.len_utf8();
    }
    i
}

// Works for every Nd code point: decimal digits come in aligned runs of ten.
fn digit_value(c: char) -> i64 {
    let mut start = c as u32;
    while char::from_u32(start - 1).is_some_and(is_nd) {
        start -= 1;
    }
    ((c as u32 - start) % 10) as i64
}

fn parse_whole(s: &str) -> Result<i64, Error> {
    let neg = s.starts_with('-');
    let mut n: i64 = 0;
    for c in s.trim_start_matches(['+', '-']).chars() {
        n = n * 10 + digit_value(c);
        if n > MAX_NUMBER {
            return Err(Error(format!("trkit: number out of range: numwords supports 0..{MAX_NUMBER}")));
        }
    }
    Ok(if neg { -n } else { n })
}

fn added_part(last: &str, kind: SuffixKind, apostrophe: bool, t: &ExceptionTable) -> String {
    let piece = rule(last, last, kind, apostrophe, t);
    match piece.strip_prefix(last) {
        Some(rest) => rest.to_string(),
        None => piece,
    }
}

fn last_word(s: &str) -> &str {
    s.rsplit(' ').next().unwrap_or(s)
}

fn number_path(
    original: &str,
    core: &str,
    tail: &str,
    kind: SuffixKind,
    apostrophe: bool,
    t: &ExceptionTable,
) -> Result<String, Error> {
    if !tail.is_empty() {
        return Ok(original.to_string());
    }
    let text = core.replace('.', ",");
    let whole = text.split(',').next().unwrap_or("");
    let reading = numwords(parse_whole(whole)?)?;
    let added = added_part(last_word(&reading), kind, apostrophe, t);
    let (sign, body) = match text.as_bytes()[0] {
        b'+' | b'-' => text.split_at(1),
        _ => ("", text.as_str()),
    };
    let mark = if apostrophe { "'" } else { "" };
    Ok(format!("{sign}{body}{mark}{added}"))
}

// The reading whose last word decides the vowel harmony, plus an optional
// explicit suffix. An abbreviations.toml entry wins; an all-caps acronym is
// otherwise read by its last letter name.
fn reading_of(word: &str) -> Option<(String, String)> {
    let bare: String = word.chars().filter(char::is_ascii_alphabetic).collect();
    let abbr = abbr_cache();
    let mut e = abbr.get(&bare).cloned().unwrap_or_default();
    if e.reading.is_empty() && e.suffix.is_empty() {
        e = abbr.get(word).cloned().unwrap_or_default();
    }
    if !e.reading.is_empty() {
        return Some((e.reading, e.suffix));
    }
    if bare.len() >= 2 && bare.to_ascii_uppercase() == bare {
        if let Some(last) = letters_cache().get(&bare[bare.len() - 1..]).filter(|l| !l.is_empty()) {
            return Some((last.clone(), String::new()));
        }
    }
    None
}

fn acronym_path(
    original: &str,
    reading: &str,
    over: &str,
    kind: SuffixKind,
    apostrophe: bool,
    t: &ExceptionTable,
) -> String {
    let mut added = over.to_string();
    if added.is_empty() {
        let last = last_word(reading);
        if last.is_empty() {
            return original.to_string();
        }
        added = added_part(last, kind, apostrophe, t);
    }
    let mark = if apostrophe { "'" } else { "" };
    format!("{original}{mark}{added}")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn basics() {
        assert_eq!(suffix("kitap", "acc").unwrap(), "kitabı");
        assert_eq!(suffix("İstanbul", "acc").unwrap(), "İstanbul'u");
        assert_eq!(suffix("İstanbul", "accusative").unwrap(), "İstanbul'u");
        assert_eq!(suffix_with("İstanbul", "loc", &SuffixOptions { apostrophe: false }).unwrap(), "İstanbulda");
        assert!(suffix("ev", "nope").is_err());
        assert_eq!(suffix("", "acc").unwrap(), "");
        assert_eq!(SuffixKind::parse("çoğul").unwrap(), SuffixKind::Plural);
        assert_eq!(match_number("12,5x"), 4);
        assert_eq!(match_number("12,x"), 2);
        assert_eq!(digit_value('٧'), 7);
    }
}
