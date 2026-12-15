package trkit

import (
	"math/rand"
	"strings"
	"testing"
	"unicode/utf8"
)

const seed = 0xC0FFEE

var alphabet = []rune("abcçdefgğhıijklmnoöprsştuüvyz" +
	"ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ" +
	"0123456789 '-.,_" +
	"\u200b\u00ad\u2019\u2014İı\u0307")

// corpus is the fixed-seed fuzz corpus shared by the property tests.
func corpus(n, maxLen int) []string {
	rng := rand.New(rand.NewSource(seed))
	out := []string{"", "I", "İ", "ı", "i", "ISPARTA", "İSTANBUL", "ışık"}
	for i := 0; i < n; i++ {
		r := make([]rune, rng.Intn(maxLen))
		for j := range r {
			r[j] = alphabet[rng.Intn(len(alphabet))]
		}
		out = append(out, string(r))
	}
	return out
}

func TestCaseGoldenPairs(t *testing.T) {
	cases := []struct{ fn, in, want string }{
		{"lower", "İSTANBUL", "istanbul"},
		{"lower", "ISPARTA", "ısparta"},
		{"lower", "KIZ", "kız"},
		{"lower", "KİLİME", "kilime"},
		{"lower", "i\u0307", "i"},
		{"lower", "ΟΔΟΣ", "οδος"},
		{"upper", "ışık", "IŞIK"},
		{"upper", "i", "İ"},
		{"upper", "straße", "STRASSE"},
		{"title", "ığdır", "Iğdır"},
		{"title", "ankara\u2019nın kitapları", "Ankara'nın Kitapları"},
		{"title", "1. sınıf ışık", "1. Sınıf Işık"},
		{"title", "t.c. kimlik", "T.C. Kimlik"},
		{"casefold", "IŞIK İSTANBUL", "isik istanbul"},
	}
	fns := map[string]func(string) string{
		"lower": Lower, "upper": Upper, "title": Title,
		"casefold": func(s string) string { return Casefold(s) },
	}
	for _, c := range cases {
		if got := fns[c.fn](c.in); got != c.want {
			t.Errorf("%s(%q) = %q, want %q", c.fn, c.in, got, c.want)
		}
	}
}

func TestCaseProperties(t *testing.T) {
	for _, s := range corpus(400, 24) {
		l, u := Lower(s), Upper(s)
		if Lower(l) != l {
			t.Errorf("P1 lower not idempotent for %q", s)
		}
		if strings.ContainsRune(u, dotAbove) {
			t.Errorf("P2 upper(%q) keeps U+0307", s)
		}
		if c := Casefold(s); Casefold(c) != c {
			t.Errorf("P3 casefold not idempotent for %q", s)
		}
		if Upper(l) != u {
			t.Errorf("P4 upper(lower(%q)) = %q, want %q", s, Upper(l), u)
		}
		if ti := Title(s); Title(ti) != ti {
			t.Errorf("P5 title not idempotent for %q", s)
		}
		if strings.ContainsRune(l, 'İ') {
			t.Errorf("lower(%q) contains U+0130", s)
		}
	}
	// P6: ASCII other than I/i follows the platform mapping
	ascii := "ABCDEFGHJKLMNOPQRSTUVWXYZabcdefghjklmnopqrstuvwxyz0123456789 !?-_.,'"
	if Lower(ascii) != strings.ToLower(ascii) || Upper(ascii) != strings.ToUpper(ascii) {
		t.Error("P6 ASCII without I/i differs from strings.ToLower/ToUpper")
	}
	// P7
	if Lower("I") != "ı" || Upper("ı") != "I" {
		t.Error("P7 lower(I) / upper(ı) changed")
	}
}

func TestEmptyIsEmpty(t *testing.T) {
	for name, fn := range map[string]func(string) string{
		"Lower": Lower, "Upper": Upper, "Title": Title, "NFC": NFC, "NFD": NFD,
		"Clean":       func(s string) string { return Clean(s) },
		"Fold":        func(s string) string { return Fold(s) },
		"Slug":        func(s string) string { return Slug(s) },
		"Normalize":   func(s string) string { return Normalize(s) },
		"FixMojibake": FixMojibake, "SearchKey": SearchKey, "StemF5": StemF5,
	} {
		if got := fn(""); got != "" {
			t.Errorf("%s(\"\") = %q", name, got)
		}
	}
}

func FuzzLower(f *testing.F) {
	for _, s := range corpus(50, 24) {
		f.Add(s)
	}
	f.Add("ΟΔΟΣ Σ.Σ ﬁ ß ǅ")
	f.Fuzz(func(t *testing.T, s string) {
		if !utf8.ValidString(s) {
			t.Skip()
		}
		l := Lower(s)
		if Lower(l) != l {
			t.Errorf("lower not idempotent for %q", s)
		}
		if strings.ContainsRune(l, 'İ') || strings.ContainsRune(Upper(s), dotAbove) {
			t.Errorf("dotted output for %q", s)
		}
	})
}
