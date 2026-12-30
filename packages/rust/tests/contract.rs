use trkit::*;

#[test]
fn numwords_strings() {
    for (input, want) in [
        ("1.000", "bin"),
        ("1.234,5", "bin iki yüz otuz dört"),
        ("1.000.5", "bir"),
        ("1234.567", "bin iki yüz otuz dört"),
        (" 45,5 ", "kırk beş"),
        ("-5", "eksi beş"),
        ("-0", "sıfır"),
        ("+1.000", "bin"),
    ] {
        assert_eq!(numwords_str(input).as_deref(), Ok(want), "{input:?}");
    }
    for input in ["", "-", "1_000", "1e3", "٧", "5.", "x5", "1000000000", "99999999999999999999"] {
        assert!(numwords_str(input).is_err(), "{input:?}");
    }
}

#[test]
fn suffix_contract() {
    for (word, kind, want) in [
        // S1
        ("çan", "acc", "çanı"),
        ("şu", "gen", "şunun"),
        // S2, S3
        ("örgü", "gen", "örgünün"),
        ("örgü", "dat", "örgüye"),
        ("örgü", "acc", "örgüyü"),
        ("örgü", "poss", "örgüsü"),
        ("araba", "ins", "arabayla"),
        ("Ankara", "eq", "Ankara'yla"),
        ("6", "ins", "6'yla"),
        ("ev", "ins", "evle"),
        // S4
        ("Zonguldak", "gen", "Zonguldak'ın"),
        ("Kerkük", "dat", "Kerkük'e"),
        ("üç", "gen", "üçün"),
        ("kırk", "gen", "kırkın"),
        ("ok", "acc", "oku"),
        ("çelenk", "acc", "çelengi"),
        ("kepenk", "gen", "kepengin"),
        // S5, S6
        ("YouTube", "gen", "YouTube'nin"),
        ("McDonald", "gen", "McDonald'ın"),
        ("İSTANBUL", "gen", "İSTANBUL'un"),
        ("TÜİK", "abl", "TÜİK'ten"),
        ("KİTAP", "acc", "KİTAP'ı"),
        // S7
        ("Ahmet", "plur", "Ahmetler"),
        ("Türk", "plur", "Türkler"),
        ("TÜİK", "plur", "TÜİK'ler"),
        ("NATO", "plur", "NATO'lar"),
        ("1980", "plur", "1980'ler"),
        ("Ankara", "dim", "Ankara'sılar"),
        ("TÜİK", "dim", "TÜİK'iler"),
        // S9, S10
        ("6", "nom", "6"),
        ("TBMM", "nom", "TBMM"),
        ("3.14", "nom", "3.14"),
        ("3.14", "dat", "3.14'e"),
        ("1.000", "dat", "1.000'e"),
        ("1.234,5", "gen", "1.234,5'ün"),
        ("-5", "dat", "-5'e"),
        ("٧", "dat", "٧"),
        // U+0307 is dropped by lower(): used to slice inside it and panic
        ("\u{307}1", "dat", "\u{307}1"),
        ("1\u{307}2", "dat", "1\u{307}2"),
    ] {
        assert_eq!(suffix(word, kind).as_deref(), Ok(want), "{word:?} {kind}");
    }
    let bare = SuffixOptions { apostrophe: false };
    assert_eq!(suffix_with("Zonguldak", "gen", &bare).as_deref(), Ok("Zonguldakın"));
}
