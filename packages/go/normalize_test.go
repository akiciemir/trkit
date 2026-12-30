package trkit

import (
	"strings"
	"testing"
	"time"
)

func TestNormalForms(t *testing.T) {
	cases := []struct{ in, nfc, nfd string }{
		{"e\u0301", "é", "e\u0301"},
		{"한", "한", "\u1112\u1161\u11ab"},
		{"\u1100\u1161", "가", "\u1100\u1161"},
		{"a\u0323\u0302", "ậ", "a\u0323\u0302"},
		{"a\u0302\u0323", "ậ", "a\u0323\u0302"}, // canonical reordering
		{"\u212b", "Å", "A\u030a"},              // singleton decomposition
		{"i\u0307", "i\u0307", "i\u0307"},       // U+0130 is a composition exclusion
	}
	for _, c := range cases {
		if got := NFC(c.in); got != c.nfc {
			t.Errorf("NFC(%q) = %q, want %q", c.in, got, c.nfc)
		}
		if got := NFD(c.in); got != c.nfd {
			t.Errorf("NFD(%q) = %q, want %q", c.in, got, c.nfd)
		}
	}
}

// An insertion sort of the marks took minutes here.
func TestCanonicalOrderIsFastOnLongMarkRuns(t *testing.T) {
	start := time.Now()
	above, below := strings.Repeat("\u0301", 200_000), strings.Repeat("\u0316", 200_000)
	if NFD("x"+above+below) != "x"+below+above {
		t.Error("marks are not in canonical order")
	}
	if d := time.Since(start); d > 10*time.Second {
		t.Errorf("NFD took %v", d)
	}
}

func TestCleanFoldSlug(t *testing.T) {
	if got := Clean("  a\u200b\u00adb\u2019c \u00a0 \u2014 d  "); got != "ab'c - d" {
		t.Errorf("Clean = %q", got)
	}
	if got := Clean(" a  b ", CleanOptions{NoCollapse: true, NoTrim: true}); got != " a  b " {
		t.Errorf("Clean keep spaces = %q", got)
	}
	if got := Clean("a\u200cb\u200ec", CleanOptions{KeepZWNJ: true, Directions: true}); got != "a\u200cbc" {
		t.Errorf("Clean zwnj/directions = %q", got)
	}
	if got := Fold("Çığlık ŞÖLENİ"); got != "ciglik soleni" {
		t.Errorf("Fold = %q", got)
	}
	if got := Fold("Ángel", FoldOptions{Diacritics: true}); got != "angel" {
		t.Errorf("Fold diacritics = %q", got)
	}
	slugs := []struct {
		in   string
		opts SlugOptions
		want string
	}{
		{"Çığlık Şöleni 2026!", SlugOptions{}, "ciglik-soleni-2026"},
		{"İstanbul'da yağmur", SlugOptions{}, "istanbulda-yagmur"},
		{"a b c", SlugOptions{Sep: "_"}, "a_b_c"},
		{"a--b c", SlugOptions{Keep: "-"}, "a-b-c"},
		{"uzun başlık metni", SlugOptions{MaxLen: 8}, "uzun"},
		{"ab", SlugOptions{MinLen: 3}, ""},
	}
	for _, c := range slugs {
		if got := Slug(c.in, c.opts); got != c.want {
			t.Errorf("Slug(%q, %+v) = %q, want %q", c.in, c.opts, got, c.want)
		}
	}
	if got := Normalize(" Ã\u00a7ok  gÃ\u00bczel ", NormalizeOptions{Mojibake: true, Fold: true}); got != "cok guzel" {
		t.Errorf("Normalize = %q", got)
	}
}

func TestFixMojibake(t *testing.T) {
	for _, s := range []string{"çiçek", "İstanbul", "ğüşıöç ĞÜŞİÖÇ", "plain ascii"} {
		if got := FixMojibake(s); got != s {
			t.Errorf("FixMojibake(%q) = %q, clean text must stay", s, got)
		}
		for i, enc := range mojiEncodings {
			var b strings.Builder
			ok := true
			for _, c := range []byte(s) {
				if c < 0x80 {
					b.WriteByte(c)
					continue
				}
				r, found := decodeByte(enc, c)
				if !found {
					ok = false
					break
				}
				b.WriteRune(r)
			}
			if ok && FixMojibake(b.String()) != s {
				t.Errorf("encoding #%d: FixMojibake(%q) = %q, want %q", i, b.String(), FixMojibake(b.String()), s)
			}
		}
	}
}

func decodeByte(enc map[rune]byte, c byte) (rune, bool) {
	for r, b := range enc {
		if b == c {
			return r, true
		}
	}
	return 0, false
}

func TestNormalizeProperties(t *testing.T) {
	for _, s := range corpus(400, 24) {
		if c := Clean(s); Clean(c) != c {
			t.Errorf("P1 clean not idempotent for %q", s)
		}
		if f := Fold(s); Fold(f) != f {
			t.Errorf("P2 fold not idempotent for %q", s)
		}
		sl := Slug(s)
		if Slug(sl) != sl {
			t.Errorf("P3 slug not idempotent for %q", s)
		}
		if strings.ContainsAny(sl, "çğıöşüâîû") || !isASCII(sl) {
			t.Errorf("P4 slug(%q) = %q is not ASCII", s, sl)
		}
		if Fold(s) != Casefold(s) {
			t.Errorf("fold and casefold differ for %q", s)
		}
	}
	for _, s := range corpus(150, 24) {
		m := FixMojibake(s)
		if FixMojibake(m) != m {
			t.Errorf("P5 fix_mojibake not idempotent for %q", s)
		}
		// P6: either unchanged or the score strictly dropped
		if m != s && mojiScore(m) >= mojiScore(s) {
			t.Errorf("P6 fix_mojibake(%q) = %q without a lower score", s, m)
		}
	}
	// P7: plain ASCII with single inner spaces passes Clean untouched
	ascii := "Hello, World! 123 a-b \"q\" (x) [y] {z} #$%&*+/:;<=>?@\\^_|~"
	if got := Clean(ascii); got != ascii {
		t.Errorf("P7 Clean changed plain ASCII: %q", got)
	}
}
