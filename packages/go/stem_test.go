package trkit

import "testing"

func TestStem(t *testing.T) {
	cases := []struct{ in, want string }{
		{"", ""},
		{"kitapları", "kitap"},
		{"KİTAPLARIMIZ", "kitap"},
		{"KITAPLARI", "kıtap"},
		{"kitap", "kitap"},
		{"İstanbul'da", "istanbul"},
		{"kitaplar", "kitap"},
		{"gözlükler", "gözlük"},
		{"evler", "ev"},
		{"arabalarınız", "araba"},
		{"Türkiye", "türki"},
		{"5", "5"},
	}
	for _, c := range cases {
		if got := Stem(c.in); got != c.want {
			t.Errorf("Stem(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

// A fresh stemmer per call: results must not depend on call order or repetition.
func TestStemFreshInstancePerCall(t *testing.T) {
	first := Stem("kitapları")
	Stem("gözlüklerin")
	Stem("arabalarımızdan")
	if got := Stem("kitapları"); got != first {
		t.Fatalf("state leaked between calls: %q then %q", first, got)
	}
}
