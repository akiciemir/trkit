package trkit

import (
	"errors"
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"
)

// SuffixKind names a Turkish noun suffix.
type SuffixKind string

// Canonical suffix kinds (spec 03 section 2).
const (
	SuffixNominative   SuffixKind = "nom"
	SuffixGenitive     SuffixKind = "gen"
	SuffixDative       SuffixKind = "dat"
	SuffixAblative     SuffixKind = "abl"
	SuffixLocative     SuffixKind = "loc"
	SuffixEquative     SuffixKind = "eq"
	SuffixInstrumental SuffixKind = "ins"
	SuffixAccusative   SuffixKind = "acc"
	SuffixPlural       SuffixKind = "plur"
	SuffixDiminutive   SuffixKind = "dim"
)

var suffixAliases = map[SuffixKind][]string{
	SuffixNominative:   {"nominal", "isim"},
	SuffixGenitive:     {"genitive", "ilgi", "genel"},
	SuffixDative:       {"dative", "yönelme", "hedef"},
	SuffixAblative:     {"ablative", "ayrilma", "çıkma"},
	SuffixLocative:     {"locative", "bulunma"},
	SuffixEquative:     {"equative", "esitlik"},
	SuffixInstrumental: {"instrumental", "arac"},
	SuffixAccusative:   {"accusative", "belirtme", "iyelik"},
	SuffixPlural:       {"plural", "cogul", "çoğul"},
	SuffixDiminutive:   nil,
}

// ParseSuffixKind maps a canonical name or an alias to its SuffixKind.
// An unknown name is an error; nothing is guessed.
func ParseSuffixKind(name string) (SuffixKind, error) {
	for k, aliases := range suffixAliases {
		if name == string(k) {
			return k, nil
		}
		for _, a := range aliases {
			if name == a {
				return k, nil
			}
		}
	}
	return "", fmt.Errorf("trkit: unknown suffix kind %q; expected one of abl, acc, dat, dim, eq, gen, ins, loc, nom, plur", name)
}

// SuffixOptions are the options of Suffix.
type SuffixOptions struct {
	NoApostrophe bool // never write the apostrophe (URLs, labels, slugs)
}

const (
	turkishVowels = "aeıioöuüâîû"
	frontVowels   = "eiöüî"
	hardConsonant = "fstkçşhp"
)

// iByVowel is the I of -(n)In and -I: the root's last vowel with a/e raised.
var iByVowel = map[rune]string{
	'a': "ı", 'e': "i", 'ı': "ı", 'i': "i",
	'o': "u", 'u': "u", 'ö': "ü", 'ü': "ü",
	'â': "ı", 'î': "i", 'û': "u",
}

var softening = map[rune]rune{'p': 'b', 'ç': 'c', 'k': 'ğ'}

func lastRune(s string) rune {
	r, _ := utf8.DecodeLastRuneInString(s)
	return r
}

func firstIsUpper(s string) bool {
	r, _ := utf8.DecodeRuneInString(s)
	return s != "" && (unicode.IsUpper(r) || unicode.Is(unicode.Other_Uppercase, r))
}

func lastVowel(s string) (rune, bool) {
	for i := len(s); i > 0; {
		r, n := utf8.DecodeLastRuneInString(s[:i])
		if strings.ContainsRune(turkishVowels, r) {
			return r, true
		}
		i -= n
	}
	return 0, false
}

func restoreCase(form, original string) string {
	if form != "" && firstIsUpper(original) {
		r, n := utf8.DecodeRuneInString(form)
		return Upper(string(r)) + form[n:]
	}
	return form
}

// Suffix attaches a noun suffix: Suffix("kitap", SuffixAccusative) == "kitabı",
// Suffix("İstanbul", SuffixAccusative) == "İstanbul'u". kind may also be an
// alias accepted by ParseSuffixKind. Only an unknown kind or a number beyond
// MaxNumber is an error.
func Suffix(word string, kind SuffixKind, opts ...SuffixOptions) (string, error) {
	kind, err := ParseSuffixKind(string(kind))
	if err != nil {
		return "", err
	}
	apostrophe := !first(opts).NoApostrophe
	word = strings.TrimFunc(word, isPySpace)
	if word == "" {
		return "", nil
	}
	t := exceptionsCache()
	if r, ok := t.Repair[word]; ok {
		word = r
	}
	original := word
	base := Lower(word)
	if base == "" {
		return "", nil
	}

	if n := matchNumber(base); n > 0 {
		return numberPath(original, base[:n], word[n:], kind, apostrophe, &t)
	}
	if reading, override, ok := readingOf(original); ok {
		return acronymPath(original, reading, override, kind, apostrophe, &t), nil
	}
	entry, ok := t.Words[base]
	if !ok {
		entry = t.Words[Fold(base)]
	}
	if form, ok := entry[string(kind)]; ok {
		return restoreCase(form, original), nil
	}
	return restoreCase(rule(base, original, kind, apostrophe, &t), original), nil
}

func rule(base, original string, kind SuffixKind, apostrophe bool, t *ExceptionTable) string {
	vowel, ok := lastVowel(base)
	if !ok {
		return base // vowel-less token ("trk") is left alone
	}
	front := strings.ContainsRune(frontVowels, vowel)
	a := "a"
	if front {
		a = "e"
	}
	endsVowel := strings.ContainsRune(turkishVowels, lastRune(base))
	absorb := vowel == 'ö' || vowel == 'ü'
	mark := ""
	if apostrophe && firstIsUpper(original) {
		mark = "'"
	}

	switch kind {
	case SuffixDiminutive:
		entry, ok := t.Words[base]
		if !ok {
			entry = t.Words[Fold(base)]
		}
		acc, ok := entry[string(SuffixAccusative)]
		if !ok {
			acc = rule(base, original, SuffixAccusative, apostrophe, t)
		}
		return rule(Lower(acc), acc, SuffixPlural, apostrophe, t)
	case SuffixNominative:
		return base
	case SuffixPlural:
		if d := t.DoubleFinal[base]; d != "" {
			return restoreCase(d, original)
		}
		return base + mark + "l" + a + "r"
	case SuffixEquative, SuffixInstrumental:
		return base + mark + "l" + a
	case SuffixAblative, SuffixLocative:
		d := "d"
		if strings.ContainsRune(hardConsonant, lastRune(base)) {
			d = "t"
		}
		if kind == SuffixAblative {
			return base + mark + d + a + "n"
		}
		return base + mark + d + a
	}

	// gen / dat / acc: the buffer appears only after a vowel-final root
	buffer := ""
	if !absorb && endsVowel {
		buffer = map[SuffixKind]string{SuffixGenitive: "n", SuffixDative: "y", SuffixAccusative: "s"}[kind]
	}
	stem := base
	if !endsVowel && !contains(t.SofteningExempt[base], string(kind)) {
		if s, ok := softening[lastRune(base)]; ok {
			stem = strings.TrimSuffix(base, string(lastRune(base))) + string(s)
		}
	}
	i, ok := iByVowel[vowel]
	if !ok {
		i = "ı"
		if front {
			i = "i"
		}
	}
	switch kind {
	case SuffixGenitive:
		return stem + mark + buffer + i + "n"
	case SuffixDative:
		return stem + mark + buffer + a
	}
	return stem + mark + buffer + i
}

func contains(list []string, s string) bool {
	for _, x := range list {
		if x == s {
			return true
		}
	}
	return false
}

// matchNumber returns the byte length of a leading [+-]?\d+([.,]\d+)* match.
func matchNumber(s string) int {
	i := 0
	if i < len(s) && (s[i] == '+' || s[i] == '-') {
		i++
	}
	j := skipDigits(s, i)
	if j == i {
		return 0
	}
	for i = j; i < len(s) && (s[i] == '.' || s[i] == ','); i = j {
		if j = skipDigits(s, i+1); j == i+1 {
			break
		}
	}
	return i
}

func skipDigits(s string, i int) int {
	for i < len(s) {
		r, n := utf8.DecodeRuneInString(s[i:])
		if !unicode.IsDigit(r) {
			break
		}
		i += n
	}
	return i
}

// digitValue works for every Nd rune: decimal digits come in aligned runs of ten.
func digitValue(r rune) int {
	start := r
	for unicode.IsDigit(start - 1) {
		start--
	}
	return int(r-start) % 10
}

var errNumberRange = errors.New("trkit: number out of range")

func parseWhole(s string) (int, error) {
	neg := strings.HasPrefix(s, "-")
	s = strings.TrimLeft(s, "+-")
	n := 0
	for _, r := range s {
		n = n*10 + digitValue(r)
		if n > MaxNumber {
			return 0, fmt.Errorf("%w: Numwords supports 0..%d", errNumberRange, MaxNumber)
		}
	}
	if neg {
		n = -n
	}
	return n, nil
}

func addedPart(last string, kind SuffixKind, apostrophe bool, t *ExceptionTable) string {
	piece := rule(last, last, kind, apostrophe, t)
	if strings.HasPrefix(piece, last) {
		return piece[len(last):]
	}
	return piece
}

func lastWord(s string) string { return s[strings.LastIndexByte(s, ' ')+1:] }

func numberPath(original, core, tail string, kind SuffixKind, apostrophe bool, t *ExceptionTable) (string, error) {
	if tail != "" {
		return original, nil // "6." keeps its punctuation, no suffix
	}
	text := strings.ReplaceAll(core, ".", ",")
	whole, _, _ := strings.Cut(text, ",")
	n, err := parseWhole(whole)
	if err != nil {
		return "", err
	}
	reading, err := Numwords(n)
	if err != nil {
		return "", err
	}
	added := addedPart(lastWord(reading), kind, apostrophe, t)
	sign, body := "", text
	if body[0] == '+' || body[0] == '-' {
		sign, body = body[:1], body[1:]
	}
	mark := ""
	if apostrophe {
		mark = "'"
	}
	return sign + body + mark + added, nil
}

func asciiLettersOnly(r rune) rune {
	if (r >= 'A' && r <= 'Z') || (r >= 'a' && r <= 'z') {
		return r
	}
	return -1
}

// readingOf returns the reading whose last word decides the vowel harmony,
// plus an optional explicit suffix. An abbreviations.toml entry wins; an
// all-caps acronym is otherwise read by its last letter name.
func readingOf(word string) (reading, override string, ok bool) {
	bare := strings.Map(asciiLettersOnly, word)
	e := abbrCache()[bare]
	if e.Reading == "" && e.Suffix == "" {
		e = abbrCache()[word]
	}
	if e.Reading != "" {
		return e.Reading, e.Suffix, true
	}
	if len(bare) >= 2 && strings.ToUpper(bare) == bare {
		if last := lettersCache()[bare[len(bare)-1:]]; last != "" {
			return last, "", true
		}
	}
	return "", "", false
}

func acronymPath(original, reading, override string, kind SuffixKind, apostrophe bool, t *ExceptionTable) string {
	added := override
	if added == "" {
		last := lastWord(reading)
		if last == "" {
			return original
		}
		added = addedPart(last, kind, apostrophe, t)
	}
	mark := ""
	if apostrophe {
		mark = "'"
	}
	return original + mark + added
}
