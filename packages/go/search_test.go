package trkit

import (
	"reflect"
	"strings"
	"testing"
	"unicode/utf8"
)

func TestSearchExamples(t *testing.T) {
	if got := SearchKey("İSTANBUL'da"); got != "istanbul'da" {
		t.Errorf("SearchKey = %q", got)
	}
	if got := StemF5("kitabımızdan"); got != "kitab" {
		t.Errorf("StemF5 = %q", got)
	}
	want := []Token{
		{"2026", "2026", "2026"}, {"yılı", "yili", "yili"},
		{"İstanbul", "istanbul", "istan"}, {"Ankara", "ankara", "ankar"},
	}
	if got := SearchTokens("2026 yılı! a b İstanbul, Ankara"); !reflect.DeepEqual(got, want) {
		t.Errorf("SearchTokens = %v", got)
	}
	if got := SearchTokens("\u2019Ali\u2019nin\u2019"); len(got) != 1 || got[0].Display != "Ali\u2019nin" {
		t.Errorf("edge apostrophes not trimmed: %v", got)
	}
}

func TestSearchProperties(t *testing.T) {
	for _, s := range corpus(400, 24) {
		k := SearchKey(s)
		if SearchKey(k) != k {
			t.Errorf("P1/P3 search_key not idempotent for %q", s)
		}
		if strings.ContainsAny(k, "çğıöşüâîû") {
			t.Errorf("P2 search_key(%q) = %q has Turkish letters", s, k)
		}
		st := StemF5(s)
		if StemF5(st) != st {
			t.Errorf("P4 stem_f5 not idempotent for %q", s)
		}
		if n := utf8.RuneCountInString(st); n > 5 && n > utf8.RuneCountInString(k) {
			t.Errorf("P7 stem_f5(%q) too long: %q", s, st)
		}
	}
	if SearchKey("IŞIK") != "isik" || SearchKey("ışık") != "isik" {
		t.Error("P5 IŞIK / ışık keys differ")
	}
	a, b := MeilisearchPreset(), MeilisearchPreset()
	if !reflect.DeepEqual(a, b) {
		t.Error("P6 preset not deterministic")
	}
	a["prefixSearch"] = "changed"
	if MeilisearchPreset()["prefixSearch"] != "last" {
		t.Error("preset shares state between calls")
	}
}
