use crate::chars::{is_apostrophe, is_case_ignorable, is_cased, is_letter, is_mark, is_py_digit};
use crate::unicode::{lower_char, nfc, upper_char};

const DOT_ABOVE: char = '\u{307}';

// Unconditional uppercase mappings longer than one code point
// (SpecialCasing.txt, Unicode 16.0.0), sorted by code point.
static SPECIAL_UPPER: &[(char, &str)] = &[
    ('\u{00DF}', "SS"),
    ('\u{0149}', "\u{02bc}N"),
    ('\u{01F0}', "J\u{030c}"),
    ('\u{0390}', "\u{0399}\u{0308}\u{0301}"),
    ('\u{03B0}', "\u{03a5}\u{0308}\u{0301}"),
    ('\u{0587}', "\u{0535}\u{0552}"),
    ('\u{1E96}', "H\u{0331}"),
    ('\u{1E97}', "T\u{0308}"),
    ('\u{1E98}', "W\u{030a}"),
    ('\u{1E99}', "Y\u{030a}"),
    ('\u{1E9A}', "A\u{02be}"),
    ('\u{1F50}', "\u{03a5}\u{0313}"),
    ('\u{1F52}', "\u{03a5}\u{0313}\u{0300}"),
    ('\u{1F54}', "\u{03a5}\u{0313}\u{0301}"),
    ('\u{1F56}', "\u{03a5}\u{0313}\u{0342}"),
    ('\u{1F80}', "\u{1f08}\u{0399}"),
    ('\u{1F81}', "\u{1f09}\u{0399}"),
    ('\u{1F82}', "\u{1f0a}\u{0399}"),
    ('\u{1F83}', "\u{1f0b}\u{0399}"),
    ('\u{1F84}', "\u{1f0c}\u{0399}"),
    ('\u{1F85}', "\u{1f0d}\u{0399}"),
    ('\u{1F86}', "\u{1f0e}\u{0399}"),
    ('\u{1F87}', "\u{1f0f}\u{0399}"),
    ('\u{1F88}', "\u{1f08}\u{0399}"),
    ('\u{1F89}', "\u{1f09}\u{0399}"),
    ('\u{1F8A}', "\u{1f0a}\u{0399}"),
    ('\u{1F8B}', "\u{1f0b}\u{0399}"),
    ('\u{1F8C}', "\u{1f0c}\u{0399}"),
    ('\u{1F8D}', "\u{1f0d}\u{0399}"),
    ('\u{1F8E}', "\u{1f0e}\u{0399}"),
    ('\u{1F8F}', "\u{1f0f}\u{0399}"),
    ('\u{1F90}', "\u{1f28}\u{0399}"),
    ('\u{1F91}', "\u{1f29}\u{0399}"),
    ('\u{1F92}', "\u{1f2a}\u{0399}"),
    ('\u{1F93}', "\u{1f2b}\u{0399}"),
    ('\u{1F94}', "\u{1f2c}\u{0399}"),
    ('\u{1F95}', "\u{1f2d}\u{0399}"),
    ('\u{1F96}', "\u{1f2e}\u{0399}"),
    ('\u{1F97}', "\u{1f2f}\u{0399}"),
    ('\u{1F98}', "\u{1f28}\u{0399}"),
    ('\u{1F99}', "\u{1f29}\u{0399}"),
    ('\u{1F9A}', "\u{1f2a}\u{0399}"),
    ('\u{1F9B}', "\u{1f2b}\u{0399}"),
    ('\u{1F9C}', "\u{1f2c}\u{0399}"),
    ('\u{1F9D}', "\u{1f2d}\u{0399}"),
    ('\u{1F9E}', "\u{1f2e}\u{0399}"),
    ('\u{1F9F}', "\u{1f2f}\u{0399}"),
    ('\u{1FA0}', "\u{1f68}\u{0399}"),
    ('\u{1FA1}', "\u{1f69}\u{0399}"),
    ('\u{1FA2}', "\u{1f6a}\u{0399}"),
    ('\u{1FA3}', "\u{1f6b}\u{0399}"),
    ('\u{1FA4}', "\u{1f6c}\u{0399}"),
    ('\u{1FA5}', "\u{1f6d}\u{0399}"),
    ('\u{1FA6}', "\u{1f6e}\u{0399}"),
    ('\u{1FA7}', "\u{1f6f}\u{0399}"),
    ('\u{1FA8}', "\u{1f68}\u{0399}"),
    ('\u{1FA9}', "\u{1f69}\u{0399}"),
    ('\u{1FAA}', "\u{1f6a}\u{0399}"),
    ('\u{1FAB}', "\u{1f6b}\u{0399}"),
    ('\u{1FAC}', "\u{1f6c}\u{0399}"),
    ('\u{1FAD}', "\u{1f6d}\u{0399}"),
    ('\u{1FAE}', "\u{1f6e}\u{0399}"),
    ('\u{1FAF}', "\u{1f6f}\u{0399}"),
    ('\u{1FB2}', "\u{1fba}\u{0399}"),
    ('\u{1FB3}', "\u{0391}\u{0399}"),
    ('\u{1FB4}', "\u{0386}\u{0399}"),
    ('\u{1FB6}', "\u{0391}\u{0342}"),
    ('\u{1FB7}', "\u{0391}\u{0342}\u{0399}"),
    ('\u{1FBC}', "\u{0391}\u{0399}"),
    ('\u{1FC2}', "\u{1fca}\u{0399}"),
    ('\u{1FC3}', "\u{0397}\u{0399}"),
    ('\u{1FC4}', "\u{0389}\u{0399}"),
    ('\u{1FC6}', "\u{0397}\u{0342}"),
    ('\u{1FC7}', "\u{0397}\u{0342}\u{0399}"),
    ('\u{1FCC}', "\u{0397}\u{0399}"),
    ('\u{1FD2}', "\u{0399}\u{0308}\u{0300}"),
    ('\u{1FD3}', "\u{0399}\u{0308}\u{0301}"),
    ('\u{1FD6}', "\u{0399}\u{0342}"),
    ('\u{1FD7}', "\u{0399}\u{0308}\u{0342}"),
    ('\u{1FE2}', "\u{03a5}\u{0308}\u{0300}"),
    ('\u{1FE3}', "\u{03a5}\u{0308}\u{0301}"),
    ('\u{1FE4}', "\u{03a1}\u{0313}"),
    ('\u{1FE6}', "\u{03a5}\u{0342}"),
    ('\u{1FE7}', "\u{03a5}\u{0308}\u{0342}"),
    ('\u{1FF2}', "\u{1ffa}\u{0399}"),
    ('\u{1FF3}', "\u{03a9}\u{0399}"),
    ('\u{1FF4}', "\u{038f}\u{0399}"),
    ('\u{1FF6}', "\u{03a9}\u{0342}"),
    ('\u{1FF7}', "\u{03a9}\u{0342}\u{0399}"),
    ('\u{1FFC}', "\u{03a9}\u{0399}"),
    ('\u{FB00}', "FF"),
    ('\u{FB01}', "FI"),
    ('\u{FB02}', "FL"),
    ('\u{FB03}', "FFI"),
    ('\u{FB04}', "FFL"),
    ('\u{FB05}', "ST"),
    ('\u{FB06}', "ST"),
    ('\u{FB13}', "\u{0544}\u{0546}"),
    ('\u{FB14}', "\u{0544}\u{0535}"),
    ('\u{FB15}', "\u{0544}\u{053b}"),
    ('\u{FB16}', "\u{054e}\u{0546}"),
    ('\u{FB17}', "\u{0544}\u{053d}"),
];

// NFC plus the one composition NFC skips: U+0130 is a composition exclusion,
// so "i" + U+0307 is folded back to "İ" here.
pub(crate) fn nfc_tr(s: &str) -> String {
    nfc(s).replace("i\u{307}", "İ")
}

/// Turkish lowercase: `I` -> `ı`, `İ` -> `i`, every other code point through
/// the Unicode lowercase table (with the Greek final sigma rule).
pub fn lower(s: &str) -> String {
    if s.is_empty() {
        return String::new();
    }
    let rs: Vec<char> = nfc_tr(s).chars().collect();
    let mut out = String::with_capacity(s.len());
    for (i, &r) in rs.iter().enumerate() {
        let c = match r {
            'I' => 'ı',
            'İ' => 'i',
            DOT_ABOVE => continue,
            'Σ' => {
                if final_sigma(&rs, i) {
                    'ς'
                } else {
                    'σ'
                }
            }
            _ => lower_char(r),
        };
        out.push(c);
    }
    // dropping U+0307 can expose a composable pair (spec 01 section 2.7)
    nfc(&out)
}

fn final_sigma(rs: &[char], i: usize) -> bool {
    let mut j = i;
    while j > 0 && is_case_ignorable(rs[j - 1]) {
        j -= 1;
    }
    if j == 0 || !is_cased(rs[j - 1]) {
        return false;
    }
    let mut k = i + 1;
    while k < rs.len() && is_case_ignorable(rs[k]) {
        k += 1;
    }
    k == rs.len() || !is_cased(rs[k])
}

/// Turkish uppercase: `i` -> `İ`, `ı` -> `I`, every other code point through
/// the full Unicode uppercase mapping (`ß` -> `SS`).
pub fn upper(s: &str) -> String {
    if s.is_empty() {
        return String::new();
    }
    // spec 01 P4 holds by construction: upper works on lower's output
    let mut out = String::with_capacity(s.len());
    for r in lower(s).chars() {
        push_upper(&mut out, r);
    }
    nfc(&out)
}

fn push_upper(out: &mut String, r: char) {
    match r {
        'i' => out.push('İ'),
        'ı' => out.push('I'),
        _ => match SPECIAL_UPPER.binary_search_by_key(&r, |&(c, _)| c) {
            Ok(i) => out.push_str(SPECIAL_UPPER[i].1),
            Err(_) => out.push(upper_char(r)),
        },
    }
}

/// Uppercases the first letter of each word, but never after an apostrophe
/// or a digit: `"ankara'nın kitapları"` -> `"Ankara'nın Kitapları"`.
/// Every apostrophe variant is written as U+0027.
pub fn title(s: &str) -> String {
    if s.is_empty() {
        return String::new();
    }
    let mut out = String::with_capacity(s.len());
    let mut at_start = true;
    for r in nfc_tr(s).chars() {
        if is_apostrophe(r) {
            out.push('\'');
            at_start = false;
        } else if r == DOT_ABOVE {
        } else if is_mark(r) {
            out.push(r); // a combining mark belongs to the letter before it
        } else if !is_letter(r) {
            out.push(r);
            at_start = !is_py_digit(r);
        } else if at_start {
            push_upper(&mut out, r);
            at_start = false;
        } else {
            out.push(r);
        }
    }
    nfc(&out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn turkish_i() {
        assert_eq!(lower("IŞIK İSTANBUL"), "ışık istanbul");
        assert_eq!(upper("ışık istanbul"), "IŞIK İSTANBUL");
        assert_eq!(title("ankara'nın kitapları"), "Ankara'nın Kitapları");
        assert_eq!(upper("straße"), "STRASSE");
        assert_eq!(lower("ΟΔΟΣ"), "\u{3bf}\u{3b4}\u{3bf}\u{3c2}");
        assert!(SPECIAL_UPPER.windows(2).all(|w| w[0].0 < w[1].0));
    }
}
