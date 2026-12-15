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
