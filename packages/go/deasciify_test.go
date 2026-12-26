package trkit

import (
	"testing"
	"unicode/utf8"
)

func TestDeasciify(t *testing.T) {
	cases := []struct{ in, want string }{
		{"", ""},
		{"Opusmegi cagristiran", "Öpüşmeği çağrıştıran"},
		{"Istanbul", "İstanbul"},
		{"istanbul", "istanbul"},
		{"ISTANBUL", "İSTANBUL"},
		{"isik", "ışık"},
		{"ISIK", "ISİK"},
		{"soguk", "soğuk"},
		{"kusagi", "kuşağı"},
		{"gul", "gül"},
		{"ogretmen", "öğretmen"},
		{"cici", "cici"},
		{"Turkiye", "Türkiye"},
		// Turkish letters are context only; only ASCII candidates change
		{"çiğ öü şı", "çığ öü şı"},
		{"kaçış", "kaçış"},
		// no candidate letters: unchanged
		{"1234 !!! xyz XYZ", "1234 !!! xyz XYZ"},
	}
	for _, c := range cases {
		if got := Deasciify(c.in); got != c.want {
			t.Errorf("Deasciify(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

// Deasciify never changes a character that is not a candidate c/g/i/o/s/u/C/G/I/O/S/U,
// and code-point length is preserved.
func TestDeasciifyOnlyChangesCandidates(t *testing.T) {
	inputs := []string{
		"", "hello world", "ÇĞIİÖŞÜ çğıiöşü", "cgiosuCGIOSU",
		"abcdefgHIJKLMN", "sayı 42'de %50", "emoji 🎉 testi", "e\u0301 combining",
		"I i I i", "Şık sık", "x\u200by", "παράδειγμα",
	}
	candidates := "cgiosuCGIOSU"
	for _, in := range inputs {
		out := Deasciify(in)
		inRs := []rune(in)
		outRs := []rune(out)
		if len(inRs) != len(outRs) {
			t.Fatalf("length changed: %q -> %q", in, out)
		}
		if utf8.RuneCountInString(in) != utf8.RuneCountInString(out) {
			t.Fatalf("code point count changed: %q -> %q", in, out)
		}
		for i, r := range inRs {
			if outRs[i] != r {
				// changed: only allowed on candidate letters
				if !containsRune(candidates, r) {
					t.Fatalf("non-candidate %q changed in %q -> %q", r, in, out)
				}
				// and it must have become the Turkish counterpart
				if !isTurkishCounterpart(r, outRs[i]) {
					t.Fatalf("candidate %q changed to %q in %q -> %q", r, outRs[i], in, out)
				}
			}
		}
	}
}

func containsRune(s string, r rune) bool {
	for _, c := range s {
		if c == r {
			return true
		}
	}
	return false
}

func isTurkishCounterpart(from, to rune) bool {
	switch from {
	case 'c':
		return to == 'ç'
	case 'C':
		return to == 'Ç'
	case 'g':
		return to == 'ğ'
	case 'G':
		return to == 'Ğ'
	case 'i':
		return to == 'ı'
	case 'I':
		return to == 'İ'
	case 'o':
		return to == 'ö'
	case 'O':
		return to == 'Ö'
	case 's':
		return to == 'ş'
	case 'S':
		return to == 'Ş'
	case 'u':
		return to == 'ü'
	case 'U':
		return to == 'Ü'
	}
	return false
}
