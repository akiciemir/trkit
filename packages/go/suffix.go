package trkit

import (
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"

	"github.com/akiciemir/trkit/packages/go/internal/number"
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
	SuffixPossessive   SuffixKind = "poss" // third person singular: arabası, evi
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
	SuffixAccusative:   {"accusative", "belirtme"},
	SuffixPossessive:   {"possessive", "iyelik"},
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
	return "", fmt.Errorf("trkit: unknown suffix kind %q; expected one of abl, acc, dat, dim, eq, gen, ins, loc, nom, plur, poss", name)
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

var errNumberRange = number.ErrRange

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

// innerCaps reports an uppercase letter after the first one: McDonald, İSTANBUL.
func innerCaps(s string) bool {
	s = NFC(s)
	_, n := utf8.DecodeRuneInString(s)
	return Lower(s[n:]) != s[n:]
}

func restoreCase(form, original string) string {
	if innerCaps(original) {
		source, base := []rune(NFC(original)), []rune(Lower(original))
		if len(source) == len(base) {
			f := []rune(form)
			k := 0
			for k < len(f) && k < len(base) && f[k] == base[k] {
				k++
			}
			return string(source[:k]) + string(f[k:])
		}
	}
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

	if n := number.Prefix(base); n > 0 {
		return numberPath(original, base[:n], word[n:], kind, apostrophe, &t)
	}
	if reading, override, ok := readingOf(original); ok {
		return acronymPath(original, reading, override, kind, apostrophe, &t), nil
	}
	kind = tableKind(kind, base)
	if !innerCaps(original) {
		if form, ok := t.Words[base][string(kind)]; ok {
			return restoreCase(form, original), nil
		}
	}
	return restoreCase(rule(base, original, kind, apostrophe, false, &t), original), nil
}

// tableKind: poss equals acc after a consonant, so the exception table keeps one form.
func tableKind(kind SuffixKind, base string) SuffixKind {
	if kind == SuffixPossessive && !strings.ContainsRune(turkishVowels, lastRune(base)) {
		return SuffixAccusative
	}
	return kind
}

// rule is the rule engine on a lowercase root; reading marks a number or
// acronym reading, which never softens and skips the word table.
func rule(base, original string, kind SuffixKind, apostrophe, reading bool, t *ExceptionTable) string {
	vowel, ok := lastVowel(base)
	if !ok || kind == SuffixNominative {
		return base // vowel-less token ("trk") is left alone
	}
	a := "a"
	if strings.ContainsRune(frontVowels, vowel) {
		a = "e"
	}
	endsVowel := strings.ContainsRune(turkishVowels, lastRune(base))
	proper := firstIsUpper(original)
	mark := ""
	if apostrophe && proper {
		mark = "'"
	}

	switch kind {
	case SuffixDiminutive:
		var entry map[string]string
		if !reading && !innerCaps(original) {
			entry = t.Words[base]
		}
		possKind := tableKind(SuffixPossessive, base)
		poss, ok := entry[string(possKind)]
		if !ok {
			poss = rule(base, original, possKind, apostrophe, reading, t)
		}
		return rule(poss, original, SuffixPlural, apostrophe, reading, t)
	case SuffixPlural:
		// a proper noun takes no apostrophe here (Türkler), inner caps do (TÜİK'ler)
		inner := innerCaps(original)
		if d := t.DoubleFinal[base]; d != "" && !inner {
			return d
		}
		if !inner || strings.ContainsRune(base, '\'') {
			mark = ""
		}
		return base + mark + "l" + a + "r"
	case SuffixEquative, SuffixInstrumental:
		if endsVowel {
			return base + mark + "yl" + a
		}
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

	// gen / dat / acc / poss: the buffer appears only after a vowel-final root
	buffer := ""
	if endsVowel {
		buffer = map[SuffixKind]string{SuffixGenitive: "n", SuffixDative: "y", SuffixAccusative: "y", SuffixPossessive: "s"}[kind]
	}
	stem := base
	if !endsVowel && !proper && !reading && !contains(t.SofteningExempt[base], string(kind)) {
		stem = soften(base)
	}
	i := iByVowel[vowel]
	switch kind {
	case SuffixGenitive:
		return stem + mark + buffer + i + "n"
	case SuffixDative:
		return stem + mark + buffer + a
	}
	return stem + mark + buffer + i
}

// soften applies p->b, ç->c, k->ğ (nk->ng) to roots of two or more vowels.
func soften(base string) string {
	last := lastRune(base)
	s, ok := softening[last]
	vowels := 0
	for _, r := range base {
		if strings.ContainsRune(turkishVowels, r) {
			vowels++
		}
	}
	if !ok || vowels < 2 {
		return base
	}
	if strings.HasSuffix(base, "nk") {
		s = 'g'
	}
	return strings.TrimSuffix(base, string(last)) + string(s)
}

func contains(list []string, s string) bool {
	for _, x := range list {
		if x == s {
			return true
		}
	}
	return false
}

func addedPart(last string, kind SuffixKind, apostrophe bool, t *ExceptionTable) string {
	piece := rule(last, last, kind, apostrophe, true, t)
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
	n, err := number.Parse(core)
	if err != nil {
		return "", err
	}
	reading, err := Numwords(n)
	if err != nil {
		return "", err
	}
	added := addedPart(lastWord(reading), kind, apostrophe, t)
	mark := ""
	if apostrophe && added != "" {
		mark = "'"
	}
	return core + mark + added, nil
}

func lettersOnly(r rune) rune {
	if unicode.IsLetter(r) {
		return r
	}
	return -1
}

func isAcronym(bare string) bool {
	return len(bare) >= 2 && strings.Trim(bare, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") == ""
}

// readingOf returns the reading whose last word decides the vowel harmony,
// plus an optional explicit suffix. An abbreviations.toml entry wins; an
// all-caps acronym is otherwise read by its last letter name.
func readingOf(word string) (reading, override string, ok bool) {
	bare := strings.Map(lettersOnly, NFC(word))
	e := abbrCache()[bare]
	if e.Reading == "" && e.Suffix == "" {
		e = abbrCache()[word]
	}
	if e.Reading != "" {
		return e.Reading, e.Suffix, true
	}
	if isAcronym(bare) {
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
	if apostrophe && added != "" {
		mark = "'"
	}
	return original + mark + added
}
