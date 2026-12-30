use crate::case::{lower, upper};
use crate::chars::{is_letter, is_py_space};
use crate::data::{abbr_cache, exceptions_cache, letters_cache, ExceptionTable};
use crate::numbers::{match_number, numwords_str};
use crate::unicode::nfc;
use crate::Error;

/// A Turkish noun suffix (spec 03 section 2).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum SuffixKind {
    /// `nom`: no suffix.
    Nominative,
    /// `gen`: -(n)In.
    Genitive,
    /// `dat`: -(y)A.
    Dative,
    /// `abl`: -DAn.
    Ablative,
    /// `loc`: -DA.
    Locative,
    /// `eq`: -(y)lA.
    Equative,
    /// `ins`: -(y)lA.
    Instrumental,
    /// `acc`: -(y)I.
    Accusative,
    /// `poss`: -(s)I, third person singular (`arabası`).
    Possessive,
    /// `plur`: -lAr.
    Plural,
    /// `dim`: the plural of `poss`.
    Diminutive,
}

const KINDS: [(SuffixKind, &str, &[&str]); 11] = [
    (SuffixKind::Nominative, "nom", &["nominal", "isim"]),
    (SuffixKind::Genitive, "gen", &["genitive", "ilgi", "genel"]),
    (SuffixKind::Dative, "dat", &["dative", "yönelme", "hedef"]),
    (SuffixKind::Ablative, "abl", &["ablative", "ayrilma", "çıkma"]),
    (SuffixKind::Locative, "loc", &["locative", "bulunma"]),
    (SuffixKind::Equative, "eq", &["equative", "esitlik"]),
    (SuffixKind::Instrumental, "ins", &["instrumental", "arac"]),
    (SuffixKind::Accusative, "acc", &["accusative", "belirtme"]),
    (SuffixKind::Possessive, "poss", &["possessive", "iyelik"]),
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
                "trkit: unknown suffix kind {name:?}; expected one of abl, acc, dat, dim, eq, gen, ins, loc, nom, plur, poss"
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

/// Options of [`suffix_with`].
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

// An uppercase letter after the first one: `McDonald`, `İSTANBUL`.
fn inner_caps(original: &str) -> bool {
    let tail: String = nfc(original).chars().skip(1).collect();
    lower(&tail) != tail
}

fn restore_case(form: String, original: &str) -> String {
    if inner_caps(original) {
        let (source, base) = (nfc(original), lower(original));
        if source.chars().count() == base.chars().count() {
            let kept = form.chars().zip(base.chars()).take_while(|(a, b)| a == b).count();
            return source.chars().take(kept).chain(form.chars().skip(kept)).collect();
        }
    }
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
/// [`crate::MAX_NUMBER`] is an error.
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
        // lower() drops U+0307, so `base` may match where the word itself does not
        let tail = original.strip_prefix(&base[..n]).unwrap_or(original);
        return number_path(original, &base[..n], tail, kind, apostrophe, t);
    }
    if let Some((reading, over)) = reading_of(original) {
        return Ok(acronym_path(original, &reading, &over, kind, apostrophe, t));
    }
    let kind = table_kind(kind, &base);
    let entry = t.words.get(&base).filter(|_| !inner_caps(original));
    if let Some(form) = entry.and_then(|e| e.get(kind.as_str())) {
        return Ok(restore_case(form.clone(), original));
    }
    Ok(restore_case(rule(&base, original, kind, apostrophe, false, t), original))
}

// `poss` equals `acc` after a consonant, so the exception table keeps one form.
fn table_kind(kind: SuffixKind, base: &str) -> SuffixKind {
    if kind == SuffixKind::Possessive && !base.ends_with(|c| VOWELS.contains(c)) {
        SuffixKind::Accusative
    } else {
        kind
    }
}

// `reading`: `base` is the last word of a number or acronym reading.
fn rule(base: &str, original: &str, kind: SuffixKind, apostrophe: bool, reading: bool, t: &ExceptionTable) -> String {
    let Some(vowel) = last_vowel(base) else {
        return base.to_string();
    };
    let front = FRONT_VOWELS.contains(vowel);
    let a = if front { "e" } else { "a" };
    let last = last_char(base).unwrap_or(' ');
    let ends_vowel = VOWELS.contains(last);
    let mark = if apostrophe && first_is_upper(original) { "'" } else { "" };

    match kind {
        SuffixKind::Diminutive => {
            let entry = t.words.get(base).filter(|_| !reading && !inner_caps(original));
            let poss_kind = table_kind(SuffixKind::Possessive, base);
            let poss = match entry.and_then(|e| e.get(poss_kind.as_str())) {
                Some(p) => p.clone(),
                None => rule(base, original, poss_kind, apostrophe, reading, t),
            };
            return rule(&poss, original, SuffixKind::Plural, apostrophe, reading, t);
        }
        SuffixKind::Nominative => return base.to_string(),
        SuffixKind::Plural => {
            let inner = inner_caps(original);
            if let Some(d) = t.double_final.get(base).filter(|d| !d.is_empty() && !inner) {
                return d.clone();
            }
            // Türk -> Türkler, but TÜİK -> TÜİK'ler
            let mark = if inner && !base.contains('\'') { mark } else { "" };
            return format!("{base}{mark}l{a}r");
        }
        SuffixKind::Equative | SuffixKind::Instrumental => {
            let y = if ends_vowel { "y" } else { "" };
            return format!("{base}{mark}{y}l{a}");
        }
        SuffixKind::Ablative | SuffixKind::Locative => {
            let d = if HARD_CONSONANTS.contains(last) { "t" } else { "d" };
            if kind == SuffixKind::Ablative {
                return format!("{base}{mark}{d}{a}n");
            }
            return format!("{base}{mark}{d}{a}");
        }
        _ => {}
    }

    // gen / dat / acc / poss: the buffer appears only after a vowel-final root
    let buffer = if ends_vowel {
        match kind {
            SuffixKind::Genitive => "n",
            SuffixKind::Possessive => "s",
            _ => "y",
        }
    } else {
        ""
    };
    let mut stem = base.to_string();
    let exempt = t.softening_exempt.get(base).is_some_and(|l| l.iter().any(|k| k == kind.as_str()));
    // proper nouns, readings and one-syllable roots keep the consonant
    let soften = !ends_vowel
        && !exempt
        && !reading
        && !first_is_upper(original)
        && base.chars().filter(|&c| VOWELS.contains(c)).count() > 1;
    if soften {
        if let Some(s) = softening(last) {
            let s = if base.ends_with("nk") { 'g' } else { s };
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

fn added_part(last: &str, kind: SuffixKind, apostrophe: bool, t: &ExceptionTable) -> String {
    let piece = rule(last, last, kind, apostrophe, true, t);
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
    let reading = numwords_str(core)?;
    let added = added_part(last_word(&reading), kind, apostrophe, t);
    let mark = if apostrophe && !added.is_empty() { "'" } else { "" };
    Ok(format!("{core}{mark}{added}"))
}

// The reading whose last word decides the vowel harmony, plus an optional
// explicit suffix. An abbreviations.toml entry wins; an all-caps acronym is
// otherwise read by its last letter name.
fn reading_of(word: &str) -> Option<(String, String)> {
    let bare: String = nfc(word).chars().filter(|&c| is_letter(c)).collect();
    let abbr = abbr_cache();
    let mut e = abbr.get(&bare).cloned().unwrap_or_default();
    if e.reading.is_empty() && e.suffix.is_empty() {
        e = abbr.get(word).cloned().unwrap_or_default();
    }
    if !e.reading.is_empty() {
        return Some((e.reading, e.suffix));
    }
    if bare.len() >= 2 && bare.bytes().all(|b| b.is_ascii_uppercase()) {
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
    let mark = if apostrophe && !added.is_empty() { "'" } else { "" };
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
        assert_eq!(match_number("٧"), 0);
    }
}
