// Deniz Yüret's decision-list method (turkish.el, MIT): each ASCII c/g/i/o/s/u
// or C/G/I/O/S/U is judged by patterns matching its context; Turkish letters
// already present are never changed.

use crate::data::{parse, DEASCIIFY_JSON};
use crate::json::Json;
use std::collections::HashMap;
use std::sync::OnceLock;

fn toggle(c: char) -> Option<char> {
    Some(match c {
        'c' => 'ç',
        'C' => 'Ç',
        'g' => 'ğ',
        'G' => 'Ğ',
        'i' => 'ı',
        'I' => 'İ',
        'o' => 'ö',
        'O' => 'Ö',
        's' => 'ş',
        'S' => 'Ş',
        'u' => 'ü',
        'U' => 'Ü',
        _ => return None,
    })
}

// A letter (ASCII + 12 Turkish) as lowercase ASCII.
fn right_ctx(c: char) -> Option<u8> {
    match c {
        'ç' | 'Ç' => Some(b'c'),
        'ğ' | 'Ğ' => Some(b'g'),
        'ı' | 'İ' => Some(b'i'),
        'ö' | 'Ö' => Some(b'o'),
        'ş' | 'Ş' => Some(b's'),
        'ü' | 'Ü' => Some(b'u'),
        c if c.is_ascii_alphabetic() => Some(c.to_ascii_lowercase() as u8),
        _ => None,
    }
}

// ASCII letters as lowercase ASCII, Turkish letters as uppercase ASCII
// (note İ -> i, ı -> I).
fn left_ctx(c: char) -> Option<u8> {
    match c {
        'ç' | 'Ç' => Some(b'C'),
        'ğ' | 'Ğ' => Some(b'G'),
        'ı' => Some(b'I'),
        'İ' => Some(b'i'),
        'ö' | 'Ö' => Some(b'O'),
        'ş' | 'Ş' => Some(b'S'),
        'ü' | 'Ü' => Some(b'U'),
        c if c.is_ascii_alphabetic() => Some(c.to_ascii_lowercase() as u8),
        _ => None,
    }
}

struct Table {
    size: usize,
    patterns: HashMap<u8, HashMap<Vec<u8>, i64>>,
}

fn table() -> &'static Table {
    static CACHE: OnceLock<Table> = OnceLock::new();
    CACHE.get_or_init(|| {
        let doc = parse("json/deasciify.json", DEASCIIFY_JSON);
        let size = doc.get("context_size").and_then(Json::as_f64).unwrap_or(10.0) as usize;
        let patterns = doc
            .get("patterns")
            .and_then(Json::as_obj)
            .map(|m| {
                m.iter()
                    .map(|(k, v)| {
                        let list = v
                            .as_obj()
                            .map(|l| {
                                l.iter()
                                    .map(|(p, r)| (p.as_bytes().to_vec(), r.as_f64().unwrap_or(0.0) as i64))
                                    .collect()
                            })
                            .unwrap_or_default();
                        (k.as_bytes()[0], list)
                    })
                    .collect()
            })
            .unwrap_or_default();
        Table { size, patterns }
    })
}

// The 2*size+1 window around the letter at `point`: middle 'X'; right half
// from the original text, stopping at the first non-letter (leaving one
// space); left half from the already-corrected text, consecutive non-letters
// as one space; padded with spaces.
fn context_for(chars: &[char], point: usize, size: usize) -> Vec<u8> {
    let mut s = vec![b' '; 2 * size + 1];
    s[size] = b'X';
    let (mut i, mut index, mut space) = (size + 1, point + 1, false);
    while i < s.len() && !space && index < chars.len() {
        match right_ctx(chars[index]) {
            Some(x) => {
                s[i] = x;
                space = false;
            }
            None => space = true,
        }
        i += 1;
        index += 1;
    }
    s.truncate(i);
    let (mut i, mut index, mut space) = (size as isize - 1, point as isize - 1, false);
    while i >= 0 && index >= 0 {
        match left_ctx(chars[index as usize]) {
            Some(x) => {
                s[i as usize] = x;
                i -= 1;
                space = false;
            }
            None => {
                if !space {
                    i -= 1;
                    space = true;
                }
            }
        }
        index -= 1;
    }
    s
}

// Lowest |rank| over every substring starting in the left half and ending in
// the right half wins; positive means the Turkish letter.
fn matches(list: Option<&HashMap<Vec<u8>, i64>>, ctx: &[u8], size: usize) -> bool {
    let Some(list) = list else { return false };
    let mut rank = 2 * list.len() as i64;
    for start in 0..=size {
        for end in size + 1..=ctx.len() {
            if let Some(&r) = list.get(&ctx[start..end]) {
                if r != 0 && r.abs() < rank.abs() {
                    rank = r;
                }
            }
        }
    }
    rank > 0
}

/// Restores Turkish letters in ASCII-typed text (spec 09). Length in code
/// points is preserved; no other character is touched.
pub fn deasciify(s: &str) -> String {
    let t = table();
    let mut chars: Vec<char> = s.chars().collect();
    for i in 0..chars.len() {
        let c = chars[i];
        let Some(to) = toggle(c) else { continue };
        let key = c.to_ascii_lowercase() as u8;
        let m = matches(t.patterns.get(&key), &context_for(&chars, i, t.size), t.size);
        if m != (c == 'I') {
            chars[i] = to;
        }
    }
    chars.into_iter().collect()
}
