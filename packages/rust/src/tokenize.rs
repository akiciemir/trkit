use crate::chars::{is_apostrophe, is_cf, is_letter, is_mark, is_nd, is_number, is_py_space};

/// The kind of a [`Token`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TokenKind {
    /// Has a letter before any apostrophe.
    Word,
    /// A run without such a letter.
    Number,
    /// Any other single code point.
    Punct,
}

impl TokenKind {
    /// `"word"`, `"number"` or `"punct"`.
    pub fn as_str(self) -> &'static str {
        match self {
            TokenKind::Word => "word",
            TokenKind::Number => "number",
            TokenKind::Punct => "punct",
        }
    }
}

/// One piece of input. `start`/`end` are code-point offsets into the
/// original string.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Token {
    /// The slice of the input.
    pub text: String,
    /// First code point.
    pub start: usize,
    /// One past the last code point.
    pub end: usize,
    /// Word, number or punctuation.
    pub kind: TokenKind,
}

fn in_lmn(c: char) -> bool {
    is_letter(c) || is_mark(c) || is_number(c)
}

fn in_run(c: char) -> bool {
    in_lmn(c) || is_cf(c)
}

/// Splits `s` into word, number and punctuation tokens (spec 07). Trailing
/// format characters (Cf) stay outside tokens; `.` and `,` between two digits
/// join a number; an apostrophe between two letter/number characters joins
/// the run; a token is a word if its head (before the first apostrophe)
/// contains a letter, else a number.
pub fn tokenize(s: &str) -> Vec<Token> {
    let rs: Vec<char> = s.chars().collect();
    let n = rs.len();
    let mut out = Vec::new();
    let mut i = 0;
    while i < n {
        let c = rs[i];
        if is_py_space(c) || is_cf(c) {
            i += 1;
            continue;
        }
        if !in_run(c) {
            out.push(Token { text: c.to_string(), start: i, end: i + 1, kind: TokenKind::Punct });
            i += 1;
            continue;
        }
        let mut j = i + 1;
        while j < n {
            let c = rs[j];
            let nxt = rs.get(j + 1).copied();
            let number_sep = (c == '.' || c == ',') && is_nd(rs[j - 1]) && nxt.is_some_and(is_nd);
            let joiner = is_apostrophe(c) && in_lmn(rs[j - 1]) && nxt.is_some_and(in_lmn);
            if !(in_run(c) || number_sep || joiner) {
                break;
            }
            j += 1;
        }
        while is_cf(rs[j - 1]) {
            j -= 1;
        }
        let run = &rs[i..j];
        let head = run.iter().position(|&c| is_apostrophe(c)).map_or(run, |k| &run[..k]);
        let kind = if head.iter().any(|&c| is_letter(c)) { TokenKind::Word } else { TokenKind::Number };
        out.push(Token { text: run.iter().collect(), start: i, end: j, kind });
        i = j;
    }
    out
}
