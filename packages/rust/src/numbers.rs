use crate::chars::is_py_space;
use crate::Error;

/// The largest absolute value [`numwords`] reads.
pub const MAX_NUMBER: i64 = 999_999_999;

const ONES: [&str; 10] = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"];
const TENS: [&str; 10] = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"];

/// The Turkish reading of `n`: `numwords(45)` is `"kırk beş"`, `numwords(1000)`
/// is `"bin"`. `|n|` must not exceed [`MAX_NUMBER`].
pub fn numwords(n: i64) -> Result<String, Error> {
    if !(-MAX_NUMBER..=MAX_NUMBER).contains(&n) {
        return Err(Error(format!("trkit: numwords supports 0..{MAX_NUMBER}, got {n}")));
    }
    if n < 0 {
        return Ok(format!("eksi {}", under_billion(-n)));
    }
    Ok(under_billion(n))
}

/// [`numwords`] for a number written as text, matching
/// `[+-]?[0-9]+([.,][0-9]+)*` after trimming. The part before the first `.` or
/// `,` is read; dots between groups of three digits are thousands separators:
/// `numwords_str("1.234,5")` is `"bin iki yüz otuz dört"`.
pub fn numwords_str(s: &str) -> Result<String, Error> {
    let t = s.trim_matches(is_py_space);
    if t.is_empty() || match_number(t) != t.len() {
        return Err(Error(format!("trkit: numwords cannot read {s:?} as a number")));
    }
    let body = t.trim_start_matches(['+', '-']);
    let (int, frac) = body.split_once(',').unwrap_or((body, ""));
    let mut groups = int.split('.');
    let grouped = groups.next().is_some_and(|g| g.len() <= 3)
        && int.contains('.')
        && groups.all(|g| g.len() == 3)
        && !frac.contains(['.', ',']);
    let whole = if grouped { int } else { int.split('.').next().unwrap_or(int) };
    let mut n: i64 = 0;
    for d in whole.bytes().filter(u8::is_ascii_digit) {
        n = n * 10 + i64::from(d - b'0');
        if n > MAX_NUMBER {
            return Err(Error(format!("trkit: number out of range: numwords supports 0..{MAX_NUMBER}")));
        }
    }
    numwords(if t.starts_with('-') { -n } else { n })
}

// Byte length of a leading [+-]?[0-9]+([.,][0-9]+)* match.
pub(crate) fn match_number(s: &str) -> usize {
    let b = s.as_bytes();
    let digits = |from: usize| b.iter().skip(from).take_while(|c| c.is_ascii_digit()).count();
    let sign = usize::from(matches!(b.first(), Some(b'+' | b'-')));
    let mut i = sign + digits(sign);
    if i == sign {
        return 0;
    }
    while matches!(b.get(i), Some(b'.' | b',')) && digits(i + 1) > 0 {
        i += 1 + digits(i + 1);
    }
    i
}

fn join(head: String, tail: String, rest: i64) -> String {
    if rest == 0 {
        head
    } else {
        format!("{head} {tail}")
    }
}

fn under_billion(n: i64) -> String {
    let (m, rest) = (n / 1_000_000, n % 1_000_000);
    if m == 0 {
        return under_million(n);
    }
    join(format!("{} milyon", under_million(m)), under_million(rest), rest)
}

fn under_million(n: i64) -> String {
    let (t, rest) = (n / 1000, n % 1000);
    if t == 0 {
        return under_thousand(n);
    }
    let head = if t > 1 { format!("{} bin", under_thousand(t)) } else { "bin".into() };
    join(head, under_thousand(rest), rest)
}

fn under_thousand(n: i64) -> String {
    let (h, rest) = (n / 100, n % 100);
    if h == 0 {
        return under_hundred(n);
    }
    let head = if h > 1 { format!("{} yüz", ONES[h as usize]) } else { "yüz".into() };
    join(head, under_hundred(rest), rest)
}

fn under_hundred(n: i64) -> String {
    let (t, o) = ((n / 10) as usize, (n % 10) as usize);
    match (t, o) {
        (0, _) => ONES[o].into(),
        (_, 0) => TENS[t].into(),
        _ => format!("{} {}", TENS[t], ONES[o]),
    }
}
