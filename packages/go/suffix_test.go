package trkit

import (
	"errors"
	"strings"
	"testing"
	"unicode/utf8"
)

func mustSuffix(t *testing.T, w string, k SuffixKind) string {
	t.Helper()
	out, err := Suffix(w, k)
	if err != nil {
		t.Fatalf("Suffix(%q, %q): %v", w, k, err)
	}
	return out
}

func TestSuffixGoldenPairs(t *testing.T) {
	cases := []struct {
		w    string
		k    SuffixKind
		want string
	}{
		{"kitap", SuffixAccusative, "kitabı"}, {"ağaç", SuffixAccusative, "ağacı"},
		{"ekmek", SuffixAccusative, "ekmeği"}, {"kitap", SuffixGenitive, "kitabın"},
		{"ağaç", SuffixGenitive, "ağacın"}, {"ekmek", SuffixGenitive, "ekmeğin"},
		{"kitap", SuffixDative, "kitaba"}, {"baba", SuffixDative, "babaya"},
		{"kedi", SuffixDative, "kediye"}, {"kitap", SuffixAblative, "kitaptan"},
		{"ev", SuffixAblative, "evden"}, {"top", SuffixAccusative, "topu"},
		{"göz", SuffixGenitive, "gözün"}, {"göz", SuffixDative, "göze"},
		{"süt", SuffixLocative, "sütte"}, {"İstanbul", SuffixAccusative, "İstanbul'u"},
		{"Ankara", SuffixGenitive, "Ankara'nın"}, {"6", SuffixDative, "6'ya"},
		{"45", SuffixLocative, "45'te"}, {"100", SuffixAblative, "100'den"},
		{"TBMM", SuffixDative, "TBMM'ye"}, {"NATO", SuffixDative, "NATO'ya"},
		{"ABD", SuffixDative, "ABD'ye"}, {"kitap", SuffixPlural, "kitaplar"},
		{"trk", SuffixAccusative, "trk"}, {"6.", SuffixDative, "6."},
	}
	for _, c := range cases {
		if got := mustSuffix(t, c.w, c.k); got != c.want {
			t.Errorf("Suffix(%q, %q) = %q, want %q", c.w, c.k, got, c.want)
		}
	}
	if got, _ := Suffix("Ankara", SuffixAblative, SuffixOptions{NoApostrophe: true}); got != "Ankaradan" {
		t.Errorf("NoApostrophe: %q", got)
	}
	if got, _ := Suffix("kitap", "çoğul"); got != "kitaplar" {
		t.Errorf("alias kind: %q", got)
	}
}

func TestParseSuffixKind(t *testing.T) {
	for name, want := range map[string]SuffixKind{
		"acc": SuffixAccusative, "belirtme": SuffixAccusative, "iyelik": SuffixPossessive, "plural": SuffixPlural,
		"yönelme": SuffixDative, "dim": SuffixDiminutive,
	} {
		if got, err := ParseSuffixKind(name); err != nil || got != want {
			t.Errorf("ParseSuffixKind(%q) = %q, %v", name, got, err)
		}
	}
	for _, bad := range []string{"", "x", "ACC", "accusativ"} {
		if _, err := ParseSuffixKind(bad); err == nil {
			t.Errorf("ParseSuffixKind(%q) must fail", bad)
		}
	}
}

func TestSuffixErrors(t *testing.T) {
	// P7: an unknown kind is an error, even for an empty word
	for _, w := range []string{"x", ""} {
		if _, err := Suffix(w, "xx"); err == nil {
			t.Errorf("Suffix(%q, xx) must fail", w)
		}
	}
	if _, err := Suffix("1234567890", SuffixDative); !errors.Is(err, errNumberRange) {
		t.Errorf("too large number: %v", err)
	}
}

func TestNumwords(t *testing.T) {
	for n, want := range map[int]string{
		0: "sıfır", 10: "on", 45: "kırk beş", 100: "yüz", 101: "yüz bir", 1000: "bin",
		1001: "bin bir", 2026: "iki bin yirmi altı", 1_000_000: "bir milyon",
		45_000_000: "kırk beş milyon", -7: "eksi yedi",
		999_999_999: "dokuz yüz doksan dokuz milyon dokuz yüz doksan dokuz bin dokuz yüz doksan dokuz",
	} {
		if got, err := Numwords(n); err != nil || got != want {
			t.Errorf("Numwords(%d) = %q, %v; want %q", n, got, err, want)
		}
	}
	if _, err := Numwords(MaxNumber + 1); err == nil {
		t.Error("Numwords past MaxNumber must fail")
	}
}

var suffixWords = []string{"kitap", "ev", "okul", "araba", "göz", "kedi", "masa", "çiçek", "gül", "kalem", "deniz", "yol"}

var allKinds = []SuffixKind{
	SuffixNominative, SuffixGenitive, SuffixDative, SuffixAblative, SuffixLocative,
	SuffixEquative, SuffixInstrumental, SuffixAccusative, SuffixPossessive, SuffixPlural, SuffixDiminutive,
}

func TestSuffixProperties(t *testing.T) {
	for _, w := range suffixWords {
		// P1
		if got := mustSuffix(t, w, SuffixNominative); got != w {
			t.Errorf("P1 Suffix(%q, nom) = %q", w, got)
		}
		// P2
		poss := mustSuffix(t, w, SuffixPossessive)
		if a, b := mustSuffix(t, poss, SuffixPlural), mustSuffix(t, w, SuffixDiminutive); a != b {
			t.Errorf("P2 %q: plur(poss) = %q, dim = %q", w, a, b)
		}
		// P3: kinds without softening keep the folded root as a prefix
		for _, k := range []SuffixKind{SuffixPlural, SuffixLocative, SuffixAblative, SuffixEquative, SuffixInstrumental} {
			if out := mustSuffix(t, w, k); !strings.HasPrefix(Fold(out), Fold(w)) {
				t.Errorf("P3 fold(%q) is not a prefix of fold(%q)", w, out)
			}
		}
	}
	// P5: proper nouns, numbers and acronyms carry the apostrophe, but not the plural of a proper noun
	for _, w := range []string{"İstanbul", "Ankara", "Ümit", "6", "45", "TBMM", "NATO"} {
		for _, k := range allKinds[1:] {
			if k == SuffixPlural && (w == "İstanbul" || w == "Ankara" || w == "Ümit") {
				continue // S7: Türkler
			}
			if out := mustSuffix(t, w, k); !strings.Contains(out, "'") {
				t.Errorf("P5 Suffix(%q, %q) = %q has no apostrophe", w, k, out)
			}
		}
	}
	// P6
	if got := mustSuffix(t, "İstanbul", SuffixAccusative); got != "İstanbul'u" {
		t.Errorf("P6 got %q", got)
	}
}

func FuzzSuffix(f *testing.F) {
	for _, s := range append(suffixWords, corpus(40, 12)...) {
		f.Add(s, "acc")
	}
	for _, s := range []string{"İstanbul", "TBMM", "Dr.", "45,5", "-7", "6.", "trk", "Ümit"} {
		for _, k := range allKinds {
			f.Add(s, string(k))
		}
	}
	f.Fuzz(func(t *testing.T, w, k string) {
		if !utf8.ValidString(w) {
			t.Skip()
		}
		out, err := Suffix(w, SuffixKind(k))
		if _, kerr := ParseSuffixKind(k); kerr != nil {
			if err == nil {
				t.Errorf("P7 unknown kind %q accepted", k)
			}
			return
		}
		if err != nil {
			if !errors.Is(err, errNumberRange) {
				t.Errorf("Suffix(%q, %q): %v", w, k, err)
			}
			return
		}
		// P4
		if Lower(strings.TrimFunc(w, isPySpace)) != "" && out == "" {
			t.Errorf("P4 Suffix(%q, %q) is empty", w, k)
		}
		// P8
		if again, _ := Suffix(w, SuffixKind(k)); again != out {
			t.Errorf("P8 Suffix(%q, %q) not deterministic", w, k)
		}
	})
}
