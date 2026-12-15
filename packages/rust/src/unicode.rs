use crate::data::{parse, NFC_JSON};
use crate::json::Json;
use std::collections::HashMap;
use std::sync::OnceLock;

// The standard library has no normaliser, so NFC/NFD run on the generated
// data/unicode/nfc.json tables plus the algorithmic Hangul branch.

pub(crate) struct Tables {
    pub version: String,
    decomp: HashMap<char, Vec<char>>,
    comp: HashMap<(char, char), char>,
    ccc: HashMap<char, u8>,
    lower: HashMap<char, char>,
    upper: HashMap<char, char>,
}

fn cp(k: &str) -> char {
    k.parse::<u32>().ok().and_then(char::from_u32).unwrap_or_else(|| panic!("trkit: bad code point in nfc.json: {k}"))
}

fn num_char(v: &Json) -> char {
    v.as_f64().and_then(|n| char::from_u32(n as u32)).unwrap_or_else(|| panic!("trkit: bad code point in nfc.json"))
}

fn char_map(doc: &Json, key: &str) -> HashMap<char, char> {
    doc.get(key)
        .and_then(Json::as_obj)
        .map(|m| m.iter().map(|(k, v)| (cp(k), num_char(v))).collect())
        .unwrap_or_default()
}

pub(crate) fn tables() -> &'static Tables {
    static CACHE: OnceLock<Tables> = OnceLock::new();
    CACHE.get_or_init(|| {
        let doc = parse("unicode/nfc.json", NFC_JSON);
        let obj = |k: &str| doc.get(k).and_then(Json::as_obj).cloned().unwrap_or_default();
        Tables {
            version: doc.get("version").and_then(Json::as_str).unwrap_or("").to_string(),
            decomp: obj("decompose")
                .iter()
                .map(|(k, v)| (cp(k), v.as_arr().map(|a| a.iter().map(num_char).collect()).unwrap_or_default()))
                .collect(),
            comp: obj("compose")
                .iter()
                .map(|(k, v)| {
                    let (a, b) = k.split_once(',').unwrap_or_else(|| panic!("trkit: bad compose key in nfc.json: {k}"));
                    ((cp(a), cp(b)), num_char(v))
                })
                .collect(),
            ccc: obj("ccc").iter().map(|(k, v)| (cp(k), v.as_f64().unwrap_or(0.0) as u8)).collect(),
            lower: char_map(&doc, "lower"),
            upper: char_map(&doc, "upper"),
        }
    })
}

const S_BASE: u32 = 0xAC00;
const L_BASE: u32 = 0x1100;
const V_BASE: u32 = 0x1161;
const T_BASE: u32 = 0x11A7;
const L_COUNT: u32 = 19;
const V_COUNT: u32 = 21;
const T_COUNT: u32 = 28;
const N_COUNT: u32 = V_COUNT * T_COUNT;
const S_COUNT: u32 = L_COUNT * N_COUNT;

fn ch(n: u32) -> char {
    char::from_u32(n).unwrap_or('\u{FFFD}')
}

fn combining_class(c: char) -> u8 {
    tables().ccc.get(&c).copied().unwrap_or(0)
}

fn decompose_char(dst: &mut Vec<char>, c: char) {
    let r = c as u32;
    if (S_BASE..S_BASE + S_COUNT).contains(&r) {
        let i = r - S_BASE;
        dst.push(ch(L_BASE + i / N_COUNT));
        dst.push(ch(V_BASE + (i % N_COUNT) / T_COUNT));
        let t = i % T_COUNT;
        if t != 0 {
            dst.push(ch(T_BASE + t));
        }
        return;
    }
    if let Some(d) = tables().decomp.get(&c) {
        for &x in d {
            decompose_char(dst, x);
        }
        return;
    }
    dst.push(c);
}

fn nfd_chars(s: &str) -> Vec<char> {
    let mut out = Vec::with_capacity(s.len());
    for c in s.chars() {
        decompose_char(&mut out, c);
    }
    for i in 1..out.len() {
        let c = combining_class(out[i]);
        if c == 0 {
            continue;
        }
        let mut j = i;
        while j > 0 && combining_class(out[j - 1]) > c {
            out.swap(j - 1, j);
            j -= 1;
        }
    }
    out
}

fn compose_pair(a: char, b: char) -> Option<char> {
    let (x, y) = (a as u32, b as u32);
    if (L_BASE..L_BASE + L_COUNT).contains(&x) && (V_BASE..V_BASE + V_COUNT).contains(&y) {
        return Some(ch(S_BASE + ((x - L_BASE) * V_COUNT + (y - V_BASE)) * T_COUNT));
    }
    if (S_BASE..S_BASE + S_COUNT).contains(&x) && (x - S_BASE) % T_COUNT == 0 && y > T_BASE && y < T_BASE + T_COUNT {
        return Some(ch(x + y - T_BASE));
    }
    tables().comp.get(&(a, b)).copied()
}

/// Canonical decomposition (NFD).
pub fn nfd(s: &str) -> String {
    if s.is_ascii() {
        return s.to_string();
    }
    nfd_chars(s).into_iter().collect()
}

/// Canonical composition (NFC).
pub fn nfc(s: &str) -> String {
    if s.is_ascii() {
        return s.to_string();
    }
    let d = nfd_chars(s);
    let mut out: Vec<char> = Vec::with_capacity(d.len());
    let mut starter: Option<usize> = None;
    let mut last_cc = 0u8;
    for c in d {
        let cc = combining_class(c);
        if let Some(st) = starter {
            if out.len() - 1 == st || (last_cc != 0 && last_cc < cc) {
                if let Some(composed) = compose_pair(out[st], c) {
                    out[st] = composed;
                    continue;
                }
            }
        }
        if cc == 0 {
            starter = Some(out.len());
        }
        last_cc = cc;
        out.push(c);
    }
    out.into_iter().collect()
}

pub(crate) fn lower_char(c: char) -> char {
    tables().lower.get(&c).copied().unwrap_or(c)
}

pub(crate) fn upper_char(c: char) -> char {
    tables().upper.get(&c).copied().unwrap_or(c)
}
