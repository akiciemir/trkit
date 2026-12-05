package trkit

import (
	"strings"
	"unicode"
)

// SearchKey is the one key index and query must share:
// Fold(Lower(NFC(t))). The output is ASCII lowercase; apostrophes are kept.
func SearchKey(t string) string {
	if t == "" {
		return ""
	}
	return Fold(Lower(NFC(t)))
}

// StemF5 is the first five runes of SearchKey(t): a cheap baseline, not a stemmer.
func StemF5(t string) string {
	key := []rune(SearchKey(t))
	if len(key) > 5 {
		key = key[:5]
	}
	return string(key)
}

// Token is one SearchTokens result.
type Token struct {
	Display string
	Key     string
	Stem    string
}

// SearchTokens splits text on every rune that is not a letter, a number or an
// apostrophe. Apostrophes at token edges are trimmed; tokens shorter than two
// runes are dropped.
func SearchTokens(text string) []Token {
	var tokens []Token
	emit := func(cur []rune) {
		display := strings.TrimFunc(string(cur), isApostrophe)
		if len([]rune(display)) <= 1 {
			return
		}
		key := SearchKey(display)
		tokens = append(tokens, Token{display, key, StemF5(key)})
	}
	var cur []rune
	for _, r := range NFC(text) {
		if unicode.IsLetter(r) || unicode.IsNumber(r) || isApostrophe(r) {
			cur = append(cur, r)
			continue
		}
		if len(cur) > 0 {
			emit(cur)
			cur = cur[:0]
		}
	}
	if len(cur) > 0 {
		emit(cur)
	}
	return tokens
}

// MeilisearchPreset returns settings ready to merge into a Meilisearch index
// configuration (spec 04 section 5). Every call returns a fresh value.
func MeilisearchPreset() map[string]any {
	return map[string]any{
		"stopWords": Stopwords(),
		"synonyms": map[string][]string{
			"tv":      {"televizyon"},
			"telefon": {"cep", "gsm"},
		},
		"typoTolerance": map[string]any{
			"enabled":             true,
			"minWordSizeForTypos": map[string]int{"oneTypo": 5, "twoTypos": 9},
			"disableOnWords":      []string{"türkiye", "istanbul"},
		},
		"separatorToIndex": []string{"'", "-"},
		"prefixSearch":     "last",
	}
}
