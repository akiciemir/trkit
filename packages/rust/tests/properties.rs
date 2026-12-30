// Spec properties (01 §6, 02 §7, 03 §15, 04 §7, 07) on seeded random inputs.

use trkit::*;

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

const ALPHABET: &[char] = &[
    'a', 'e', 'i', 'ı', 'o', 'ö', 'u', 'ü', 'I', 'İ', 'Ş', 'ş', 'Ç', 'ç', 'Ğ', 'ğ', 'k', 'p', 't', 'â', 'î', 'û', 'é',
    'ñ', 'ß', 'Σ', 'σ', 'Ä', 'Ã', '\u{307}', '\u{301}', '\u{308}', ' ', ' ', '\t', '\n', '\u{a0}', '\u{200b}',
    '\u{200c}', '\u{ad}', '\u{200e}', '\'', '\u{2019}', '`', '-', '\u{2014}', '.', ',', '!', '?', '0', '7', '٣', '²',
    '①', '"', '\u{201c}', 'Â', 'Ä', '\u{9f}', '€', '😀', 'ǅ', 'ﬁ',
];

fn corpus(n: usize, max_len: usize) -> Vec<String> {
    let mut rng = Rng(0xC0FFEE);
    (0..n).map(|_| (0..rng.below(max_len + 1)).map(|_| ALPHABET[rng.below(ALPHABET.len())]).collect()).collect()
}

#[test]
fn case_properties() {
    for s in corpus(3000, 16) {
        let l = lower(&s);
        assert!(lower(&l) == l, "P1 lower not idempotent for {s:?}");
        assert!(!upper(&s).contains('\u{307}'), "P2 upper({s:?}) keeps U+0307");
        let c = casefold(&s);
        assert!(casefold(&c) == c, "P3 casefold not idempotent for {s:?}");
        assert!(upper(&l) == upper(&s), "P4 upper(lower({s:?}))");
        let t = title(&s);
        assert!(title(&t) == t, "P5 title not idempotent for {s:?}");
    }
    let ascii: String = (0x20u8..0x7f).map(char::from).filter(|c| !matches!(c, 'I' | 'i')).collect();
    assert_eq!(lower(&ascii), ascii.to_lowercase(), "P6 lower");
    assert_eq!(upper(&ascii), ascii.to_uppercase(), "P6 upper");
    assert_eq!(lower("I"), "ı", "P7");
    assert_eq!(upper("ı"), "I", "P7");
}

fn moji_score(s: &str) -> usize {
    s.chars().filter(|&c| ('\u{80}'..='\u{9f}').contains(&c) || "ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö".contains(c)).count()
}

#[test]
fn normalize_properties() {
    let mut samples = corpus(3000, 16);
    samples.extend(["Ä°stanbul", "Ã§alÄ±ÅŸma", "ÅžÄ°ÅžLÄ°", "kÃ¶prÃ¼"].map(String::from));
    for s in &samples {
        let c = clean(s);
        assert_eq!(clean(&c), c, "P1 clean not idempotent for {s:?}");
        let f = fold(s);
        assert!(fold(&f) == f, "P2 fold not idempotent for {s:?}");
        let sl = slug(s);
        assert_eq!(slug(&sl), sl, "P3 slug not idempotent for {s:?}");
        assert!(!sl.contains(|c| "çğıöşüâîû".contains(c)), "P4 slug({s:?}) = {sl:?}");
        let m = fix_mojibake(s);
        assert_eq!(fix_mojibake(&m), m, "P5 fix_mojibake not idempotent for {s:?}");
        assert!(m == *s || moji_score(&m) < moji_score(s), "P6 fix_mojibake({s:?}) = {m:?}");
    }
    assert_eq!(clean("plain ascii text, 42!"), "plain ascii text, 42!", "P7");
    assert_eq!(fix_mojibake("Ä°stanbul"), "İstanbul");
}

// An insertion sort of the marks took minutes here.
#[test]
fn canonical_order_is_fast_on_long_mark_runs() {
    let start = std::time::Instant::now();
    let (above, below) = ("\u{301}".repeat(200_000), "\u{316}".repeat(200_000));
    assert!(nfd(&format!("x{above}{below}")) == format!("x{below}{above}"));
    assert!(start.elapsed().as_secs() < 20, "nfd took {:?}", start.elapsed());
}

const WORDS: &[&str] =
    &["kitap", "ev", "okul", "araba", "göz", "kedi", "masa", "çiçek", "gül", "kalem", "deniz", "yol"];

const KINDS: [&str; 11] = ["nom", "gen", "dat", "abl", "loc", "eq", "ins", "acc", "poss", "plur", "dim"];

#[test]
fn suffix_properties() {
    for w in exceptions().words.keys() {
        let poss = suffix(w, "poss").unwrap();
        assert_eq!(suffix(&poss, "plur").unwrap(), suffix(w, "dim").unwrap(), "P2 exception word {w}");
    }
    for &w in WORDS {
        assert_eq!(suffix(w, "nom").unwrap(), w, "P1 {w}");
        let poss = suffix(w, "poss").unwrap();
        assert_eq!(suffix(&poss, "plur").unwrap(), suffix(w, "dim").unwrap(), "P2 {w}");
        for k in ["plur", "loc", "abl", "eq", "ins"] {
            let out = suffix(w, k).unwrap();
            assert!(fold(&out).starts_with(&fold(w)), "P3 fold({w:?}) not a prefix of fold({out:?})");
        }
    }
    for w in ["İstanbul", "Ankara", "Ümit", "6", "45", "TBMM", "NATO"] {
        for k in &KINDS[1..] {
            let out = suffix(w, k).unwrap();
            let proper_plural = *k == "plur" && ["İstanbul", "Ankara", "Ümit"].contains(&w);
            assert_eq!(out.contains('\''), !proper_plural, "P5 suffix({w:?}, {k}) = {out:?}");
        }
    }
    assert_eq!(suffix("İstanbul", "gen").unwrap(), "İstanbul'un", "P6");
    for k in ["x", "", "ACC", "accusativ"] {
        assert!(suffix("ev", k).is_err(), "P7 unknown kind {k:?} accepted");
        assert!(suffix("", k).is_err(), "P7 unknown kind {k:?} accepted for an empty word");
    }
    let mut samples = corpus(400, 10);
    samples.extend(["Dr.", "45,5", "-7", "6.", "trk"].map(String::from));
    for w in samples.iter().filter(|w| !w.trim().is_empty()) {
        for k in KINDS {
            let Ok(out) = suffix(w, k) else { continue };
            let base_empty =
                lower(w.trim_matches(|c: char| c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c))).is_empty();
            assert!(base_empty || !out.is_empty(), "P4 suffix({w:?}, {k}) is empty");
            assert_eq!(suffix(w, k).ok(), Some(out), "P8 suffix({w:?}, {k}) not deterministic");
        }
    }
    assert!(suffix("1000000000", "acc").is_err());
    assert!(numwords(MAX_NUMBER + 1).is_err());
    assert_eq!(numwords(-45).unwrap(), "eksi kırk beş");
}

#[test]
fn search_properties() {
    for s in corpus(3000, 16) {
        let k = search_key(&s);
        assert!(search_key(&k) == k, "P1/P3 search_key not idempotent for {s:?}");
        assert!(!k.contains(|c| "çğıöşüâîû".contains(c)), "P2 search_key({s:?}) = {k:?}");
        let st = stem_f5(&s);
        assert!(stem_f5(&st) == st, "P4 stem_f5 not idempotent for {s:?}");
        assert!(st.chars().count() <= 5.max(k.chars().count()), "P7 stem_f5({s:?}) = {st:?}");
    }
    assert!(search_key("IŞIK") == search_key("ışık") && search_key("ışık") == "isik", "P5");
    assert_eq!(meilisearch_preset(), meilisearch_preset(), "P6");
}

#[test]
fn tokenize_properties() {
    let is_space_or_cf = |c: char| {
        c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c) || "\u{ad}\u{200b}\u{200c}\u{200e}\u{feff}".contains(c)
    };
    for s in corpus(3000, 24) {
        let chars: Vec<char> = s.chars().collect();
        let toks = tokenize(&s);
        let mut prev = 0;
        for t in &toks {
            assert_eq!(chars[t.start..t.end].iter().collect::<String>(), t.text, "P1 on {s:?}");
            assert!(t.start >= prev && t.end > t.start, "P2 on {s:?}");
            if t.kind == TokenKind::Punct {
                assert_eq!(t.end - t.start, 1, "P4 on {s:?}");
            }
            assert!(
                chars[prev..t.start].iter().all(|&c| is_space_or_cf(c)),
                "P3 on {s:?}: {:?}",
                &chars[prev..t.start]
            );
            prev = t.end;
        }
        assert!(chars[prev..].iter().all(|&c| is_space_or_cf(c)), "P3 after last token on {s:?}");
    }
}

#[test]
fn stem_and_deasciify() {
    assert_eq!(stem(""), "");
    assert_eq!(deasciify(""), "");
    for s in corpus(500, 20) {
        let d = deasciify(&s);
        assert_eq!(d.chars().count(), s.chars().count(), "deasciify keeps the length of {s:?}");
    }
    assert_eq!(deasciify("Turkiye"), "Türkiye");
}

#[test]
fn data_tables() {
    let m = data_manifest();
    assert_eq!(m.spec, SPEC_VERSION);
    assert_eq!(unicode_version(), "16.0.0");
    assert!(!m.files.is_empty());
    assert_eq!(abbreviations().get("TBMM").map(String::as_str), Some("te be me me"));
    assert_eq!(letters().get("Ç").map(String::as_str), Some("çe"));
    assert!(stopwords().iter().all(|w| w.is_ascii()));
    let mut over = ExceptionTable::default();
    over.repair.insert("x".into(), "y".into());
    assert_eq!(load_exceptions(&over).repair.get("x").map(String::as_str), Some("y"));
    assert!(!exceptions().repair.contains_key("x"));
}

#[test]
fn readme_examples() -> Result<(), Error> {
    assert_eq!(lower("ISPARTA"), "ısparta");
    assert_eq!(upper("istanbul"), "İSTANBUL");
    assert_eq!(title("ankara'nın kitapları"), "Ankara'nın Kitapları");
    assert_eq!(fold("Çığlık Şöleni"), "ciglik soleni");
    assert_eq!(slug("Çığlık Şöleni 2026!"), "ciglik-soleni-2026");
    assert_eq!(fix_mojibake("Ã§iÃ§ek"), "çiçek");
    assert_eq!(search_key("İSTANBUL'da"), "istanbul'da");
    assert_eq!(suffix("kitap", "acc")?, "kitabı");
    assert_eq!(suffix("İstanbul", "acc")?, "İstanbul'u");
    assert_eq!(suffix("TBMM", "dat")?, "TBMM'ye");
    assert_eq!(SuffixKind::parse("çoğul")?, SuffixKind::Plural);
    assert_eq!(numwords(2026)?, "iki bin yirmi altı");
    assert_eq!(numwords_str("1.234,5")?, "bin iki yüz otuz dört");
    let t = &tokenize("İstanbul'da 1.000,50 TL.")[0];
    assert_eq!((t.text.as_str(), t.start, t.end, t.kind), ("İstanbul'da", 0, 11, TokenKind::Word));
    assert_eq!(stem("kitapları"), "kitap");
    assert_eq!(deasciify("Opusmegi cagristiran"), "Öpüşmeği çağrıştıran");
    assert_eq!(suffix_with("Ankara", "abl", &SuffixOptions { apostrophe: false })?, "Ankaradan");
    let o = SlugOptions { sep: "_".into(), max_len: 40, ..Default::default() };
    assert_eq!(slug_with("Çığlık Şöleni 2026!", &o), "ciglik_soleni_2026");
    Ok(())
}
