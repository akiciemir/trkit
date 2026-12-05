package trkit

import (
	"math/rand"
	"testing"
	"unicode"
	"unicode/utf8"
)

func TestTokenizeExamples(t *testing.T) {
	cases := []struct {
		in   string
		want []TokenizeToken
	}{
		{"İstanbul'da 1.000,50 TL.", []TokenizeToken{
			{"İstanbul'da", 0, 11, TokenWord},
			{"1.000,50", 12, 20, TokenNumber},
			{"TL", 21, 23, TokenWord},
			{".", 23, 24, TokenPunct},
		}},
		{"2026'da %50", []TokenizeToken{
			{"2026'da", 0, 7, TokenNumber},
			{"%", 8, 9, TokenPunct},
			{"50", 9, 11, TokenNumber},
		}},
		{"H2O 5inci", []TokenizeToken{
			{"H2O", 0, 3, TokenWord},
			{"5inci", 4, 9, TokenWord},
		}},
		{"kel\u00adime\u200b son", []TokenizeToken{
			{"kel\u00adime", 0, 7, TokenWord},
			{"son", 9, 12, TokenWord},
		}},
		{"Dr. Ayşe", []TokenizeToken{
			{"Dr", 0, 2, TokenWord},
			{".", 2, 3, TokenPunct},
			{"Ayşe", 4, 8, TokenWord},
		}},
		{"", nil},
		{"   \t\n", nil},
	}
	for _, c := range cases {
		got := Tokenize(c.in)
		if len(got) != len(c.want) {
			t.Fatalf("Tokenize(%q): got %v want %v", c.in, got, c.want)
		}
		for i := range got {
			if got[i] != c.want[i] {
				t.Fatalf("Tokenize(%q)[%d]: got %v want %v", c.in, i, got[i], c.want[i])
			}
		}
	}
}

// codePointSlice returns s[start:end] by code point offsets.
func codePointSlice(s string, start, end int) string {
	rs := []rune(s)
	return string(rs[start:end])
}

// Spec 07 properties P1-P4 on seeded random inputs.
func TestTokenizePropertiesSeeded(t *testing.T) {
	rng := rand.New(rand.NewSource(20261201))
	alphabet := []rune("abcçğıİöşüI0123456789 .,'’`-!?:;%­​‎éΩж中")
	const iters = 500
	for it := 0; it < iters; it++ {
		n := rng.Intn(40)
		rs := make([]rune, n)
		for i := range rs {
			rs[i] = alphabet[rng.Intn(len(alphabet))]
		}
		s := string(rs)
		toks := Tokenize(s)
		prevEnd := 0
		sRs := []rune(s)
		for k, tk := range toks {
			// P1: s[start:end] == text
			if got := string(sRs[tk.Start:tk.End]); got != tk.Text {
				t.Fatalf("P1 violated on %q token %d: %v", s, k, tk)
			}
			if codePointSlice(s, tk.Start, tk.End) != tk.Text {
				t.Fatalf("P1 (code points) violated on %q token %d: %v", s, k, tk)
			}
			// P2: tokens ordered, non-overlapping
			if tk.Start < prevEnd || tk.Start >= tk.End {
				t.Fatalf("P2 violated on %q token %d: %v", s, k, tk)
			}
			// P4: punct tokens are a single code point
			if tk.Kind == TokenPunct && tk.End-tk.Start != 1 {
				t.Fatalf("P4 violated on %q token %d: %v", s, k, tk)
			}
			if tk.Kind != TokenWord && tk.Kind != TokenNumber && tk.Kind != TokenPunct {
				t.Fatalf("unknown kind on %q token %d: %v", s, k, tk)
			}
			prevEnd = tk.End
		}
		// P3: everything outside tokens is whitespace or Cf
		if len(toks) > 0 {
			if !onlyWSorCf(string(sRs[:toks[0].Start])) {
				t.Fatalf("P3 violated before first token on %q", s)
			}
			for k := 1; k < len(toks); k++ {
				if !onlyWSorCf(string(sRs[toks[k-1].End:toks[k].Start])) {
					t.Fatalf("P3 violated between tokens on %q", s)
				}
			}
			if !onlyWSorCf(string(sRs[toks[len(toks)-1].End:])) {
				t.Fatalf("P3 violated after last token on %q", s)
			}
		} else if !onlyWSorCf(s) {
			t.Fatalf("P3 violated with no tokens on %q", s)
		}
	}
}

func onlyWSorCf(s string) bool {
	for _, r := range s {
		if !isPySpace(r) && !unicode.Is(unicode.Cf, r) {
			return false
		}
	}
	return true
}

func TestTokenizePunctSingleCodePoint(t *testing.T) {
	// emoji + ZWJ sequences: each emoji code point is its own punct token;
	// Cf ZWJ joins the run but is trimmed at token edges.
	toks := Tokenize("a👩‍👩‍👧‍👦b")
	if len(toks) != 6 || toks[1].Kind != TokenPunct || toks[len(toks)-1].Text != "b" {
		t.Fatalf("ZWJ splitting wrong: %v", toks)
	}
	for _, tk := range toks {
		if tk.Kind == TokenPunct && utf8.RuneCountInString(tk.Text) != 1 {
			t.Fatalf("punct token not single code point: %v", tk)
		}
	}
}
