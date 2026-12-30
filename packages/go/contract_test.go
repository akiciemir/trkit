package trkit

import (
	"testing"

	"github.com/akiciemir/trkit/packages/go/internal/number"
)

func TestNumberText(t *testing.T) {
	for in, want := range map[string]int{
		"45,5": 45, " +7 ": 7, "-5": -5, "-0": 0, "3.14": 3,
		"1.000": 1000, "1.234,5": 1234, "-1.000.000": -1000000, "1000.000": 1000,
	} {
		if got, err := number.Parse(in); err != nil || got != want {
			t.Errorf("Parse(%q) = %d, %v; want %d", in, got, err, want)
		}
	}
	for _, bad := range []string{"", "-", "+-5", "5.", ",5", "1 000", "1_000", "٥", "1e3", "1234567890"} {
		if n, err := number.Parse(bad); err == nil {
			t.Errorf("Parse(%q) = %d, want error", bad, n)
		}
	}
}

func TestSuffixContract(t *testing.T) {
	for _, c := range []struct {
		word string
		kind SuffixKind
		want string
	}{
		{"örgü", "gen", "örgünün"}, {"örgü", "dat", "örgüye"}, {"örgü", "acc", "örgüyü"}, {"örgü", "poss", "örgüsü"},
		{"araba", "eq", "arabayla"}, {"Ankara", "ins", "Ankara'yla"}, {"6", "ins", "6'yla"}, {"ev", "ins", "evle"},
		{"Zonguldak", "gen", "Zonguldak'ın"}, {"Kerkük", "dat", "Kerkük'e"},
		{"kırk", "gen", "kırkın"}, {"ok", "acc", "oku"}, {"çelenk", "acc", "çelengi"}, {"kepenk", "gen", "kepengin"},
		{"YouTube", "gen", "YouTube'nin"}, {"McDonald", "gen", "McDonald'ın"}, {"İSTANBUL", "gen", "İSTANBUL'un"},
		{"TÜİK", "abl", "TÜİK'ten"}, {"KİTAP", "acc", "KİTAP'ı"},
		{"Ahmet", "plur", "Ahmetler"}, {"Türk", "plur", "Türkler"}, {"TÜİK", "plur", "TÜİK'ler"},
		{"1980", "plur", "1980'ler"}, {"NATO", "plur", "NATO'lar"},
		{"Ankara", "dim", "Ankara'sılar"}, {"TÜİK", "dim", "TÜİK'iler"},
		{"6", "nom", "6"}, {"TBMM", "nom", "TBMM"},
		{"3.14", "nom", "3.14"}, {"3.14", "dat", "3.14'e"}, {"1.000", "dat", "1.000'e"},
		{"1.234,5", "gen", "1.234,5'ün"}, {"-5", "dat", "-5'e"}, {"٥", "dat", "٥"},
	} {
		if got := mustSuffix(t, c.word, c.kind); got != c.want {
			t.Errorf("Suffix(%q, %q) = %q, want %q", c.word, c.kind, got, c.want)
		}
	}
	got, _ := Suffix("Zonguldak", SuffixGenitive, SuffixOptions{NoApostrophe: true})
	if got != "Zonguldakın" {
		t.Errorf("NoApostrophe proper noun: %q", got)
	}
	// S1: no folded second lookup, çan must not use the entry of can
	if got := mustSuffix(t, "çan", SuffixAccusative); got != "çanı" {
		t.Errorf("çan acc = %q", got)
	}
}
