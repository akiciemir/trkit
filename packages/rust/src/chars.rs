use crate::ucd::{category, Gc};

pub(crate) fn is_letter(c: char) -> bool {
    matches!(category(c), Gc::Lu | Gc::Ll | Gc::Lt | Gc::Lm | Gc::Lo)
}

pub(crate) fn is_mark(c: char) -> bool {
    matches!(category(c), Gc::Mn | Gc::Mc | Gc::Me)
}

pub(crate) fn is_number(c: char) -> bool {
    matches!(category(c), Gc::Nd | Gc::Nl | Gc::No)
}

pub(crate) fn is_nd(c: char) -> bool {
    category(c) == Gc::Nd
}

pub(crate) fn is_cf(c: char) -> bool {
    category(c) == Gc::Cf
}

pub(crate) fn is_cased(c: char) -> bool {
    c.is_lowercase() || c.is_uppercase() || category(c) == Gc::Lt
}

pub(crate) fn is_case_ignorable(c: char) -> bool {
    matches!(category(c), Gc::Mn | Gc::Me | Gc::Cf | Gc::Lm | Gc::Sk)
        || "'.:\u{b7}\u{387}\u{55f}\u{5f4}\u{2018}\u{2019}\u{2024}\u{2027}\u{fe13}\u{fe52}\u{fe55}\u{ff07}\u{ff0e}\u{ff1a}"
            .contains(c)
}

// Non-Nd code points with Numeric_Type=Digit (superscripts, circled digits).
const OTHER_DIGITS: [(u32, u32); 20] = [
    (0xB2, 0xB3),
    (0xB9, 0xB9),
    (0x1369, 0x1371),
    (0x19DA, 0x19DA),
    (0x2070, 0x2070),
    (0x2074, 0x2079),
    (0x2080, 0x2089),
    (0x2460, 0x2468),
    (0x2474, 0x247C),
    (0x2488, 0x2490),
    (0x24EA, 0x24EA),
    (0x24F5, 0x24FD),
    (0x24FF, 0x24FF),
    (0x2776, 0x277E),
    (0x2780, 0x2788),
    (0x278A, 0x2792),
    (0x10A40, 0x10A43),
    (0x10E60, 0x10E68),
    (0x11052, 0x1105A),
    (0x1F100, 0x1F10A),
];

pub(crate) fn is_py_digit(c: char) -> bool {
    let cp = c as u32;
    is_nd(c) || OTHER_DIGITS.iter().any(|&(a, b)| a <= cp && cp <= b)
}

pub(crate) fn is_apostrophe(c: char) -> bool {
    matches!(c, '\'' | '\u{2019}' | 'ʼ' | '\u{2018}' | '\u{b4}' | '`')
}

pub(crate) fn is_py_space(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}
