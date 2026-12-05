package trkit

import (
	"strings"
	"unicode"
	"unicode/utf8"
)

// Form selects the Unicode normalisation applied first by Clean, Slug and
// Normalize. The zero value means FormNFC.
type Form string

// Supported forms. NFKC/NFKD are not available: the embedded tables hold
// canonical mappings only. Any other value panics.
const (
	FormNFC  Form = "NFC"
	FormNFD  Form = "NFD"
	FormNone Form = "none"
)

// CleanOptions are the options of Clean; the zero value is the default.
type CleanOptions struct {
	Form       Form
	NoCollapse bool // keep whitespace runs instead of collapsing them to one space
	NoTrim     bool // keep leading and trailing whitespace
	Directions bool // also remove bidi marks (U+200E, U+202A..U+202E, ...)
	KeepZWNJ   bool // keep U+200C
}

// FoldOptions are the options of Fold and Casefold.
type FoldOptions struct {
	Diacritics bool // also drop Latin combining marks (U+0300..U+036F) after NFD
}

// SlugOptions are the options of Slug; the embedded CleanOptions run first.
type SlugOptions struct {
	CleanOptions
	Sep    string // separator, "-" when empty
	Keep   string // extra runes kept as they are
	MaxLen int    // cut at the last separator before MaxLen runes; <= 0 means no limit
	MinLen int    // shorter results become ""
}

// NormalizeOptions are the options of Normalize.
type NormalizeOptions struct {
	CleanOptions
	Mojibake        bool // run FixMojibake first
	Fold            bool // fold to ASCII at the end
	StripDiacritics bool // fold and drop Latin combining marks
}

func first[T any](opts []T) T {
	var o T
	if len(opts) > 0 {
		o = opts[0]
	}
	return o
}

func applyForm(s string, f Form) string {
	switch f {
	case "", FormNFC:
		return NFC(s)
	case FormNFD:
		return NFD(s)
	case FormNone:
		return s
	}
	panic("trkit: unsupported normalisation form " + string(f))
}

// isPySpace matches str.isspace() of the reference port.
func isPySpace(r rune) bool { return unicode.IsSpace(r) || (r >= 0x1c && r <= 0x1f) }

func isCleanSpace(r rune) bool {
	switch r {
	case '\u00a0', '\u1680', '\u202f', '\u205f', '\u3000', '\t', '\n', '\r', '\v', '\f':
		return true
	}
	return r >= '\u2000' && r <= '\u200a'
}

func isDirection(r rune) bool {
	return r == '\u200e' || r == '\u200f' || (r >= '\u202a' && r <= '\u202e') || (r >= '\u2066' && r <= '\u2069')
}

func isZeroWidth(r rune) bool {
	return r == '\u200b' || r == '\u200c' || r == '\u200d' || r == '\ufeff' || r == '\u2060'
}

func punct(r rune) rune {
	switch r {
	case '\u2019', 'ʼ', '\u2018', '\u00b4', '`':
		return '\''
	case '\u201c', '\u201d':
		return '"'
	case '\u2013', '\u2014', '\u2012', '\u2212':
		return '-'
	}
	return r
}

// Clean strips invisible characters, unifies apostrophes, quotes, dashes and
// spaces, then collapses and trims whitespace.
func Clean(s string, opts ...CleanOptions) string {
	if s == "" {
		return ""
	}
	o := first(opts)
	var kept strings.Builder
	for _, r := range s {
		switch {
		case o.Directions && isDirection(r):
		case isZeroWidth(r) && !(o.KeepZWNJ && r == '\u200c'):
		case r == '\u00ad':
		default:
			kept.WriteRune(r)
		}
	}
	// The form step runs after removals so a removed rune cannot leave a composable pair (spec 02 P1).
	var b strings.Builder
	for _, r := range applyForm(kept.String(), o.Form) {
		switch {
		case isCleanSpace(r):
			b.WriteByte(' ')
		default:
			b.WriteRune(punct(r))
		}
	}
	s = b.String()
	if !o.NoCollapse {
		s = strings.Join(strings.FieldsFunc(s, isPySpace), " ")
	}
	if !o.NoTrim {
		s = strings.TrimFunc(s, isPySpace)
	}
	return s
}

var foldMap = map[rune]rune{
	'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u',
	'â': 'a', 'î': 'i', 'û': 'u', 'é': 'e', 'è': 'e', 'ñ': 'n',
}

// Fold lowercases with the Turkish table and folds Turkish letters to ASCII:
// fold(s) = fold_map(Lower(NFC(s))). Unknown runes are kept.
func Fold(s string, opts ...FoldOptions) string {
	s = Lower(s)
	if s == "" {
		return ""
	}
	if first(opts).Diacritics {
		s = strings.Map(func(r rune) rune {
			if r >= 0x0300 && r < 0x0370 {
				return -1
			}
			return r
		}, NFD(s))
	}
	// folding can expose a composable pair (û + U+0301, o + U+0308), so fold
	// again until nothing changes; a changing pass always composes, so it ends
	out := foldPass(s)
	for again := foldPass(out); again != out; again = foldPass(out) {
		out = again
	}
	return out
}

func foldPass(s string) string {
	return NFC(strings.Map(func(r rune) rune {
		if m, ok := foldMap[r]; ok {
			return m
		}
		return r
	}, s))
}

// Casefold is the comparison key; it is identical to Fold.
func Casefold(s string, opts ...FoldOptions) string { return Fold(s, opts...) }

// Slug builds a URL/ID-safe key: Clean, Fold, then every rune outside
// [a-z0-9] and Keep becomes Sep. Apostrophes are dropped, not separators:
// "İstanbul'da yağmur" -> "istanbulda-yagmur".
func Slug(s string, opts ...SlugOptions) string {
	o := first(opts)
	s = Fold(Clean(s, o.CleanOptions))
	if s == "" {
		return ""
	}
	sep := o.Sep
	if sep == "" {
		sep = "-"
	}
	var b strings.Builder
	lastSep := false
	for _, r := range s {
		kept := strings.ContainsRune(o.Keep, r)
		if r == '\'' && !kept {
			continue
		}
		e := sep
		if (r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') || kept {
			e = string(r)
		}
		// a kept rune equal to the separator collapses like one
		if e == sep && lastSep {
			continue
		}
		lastSep = e == sep
		b.WriteString(e)
	}
	result := strings.Trim(b.String(), sep)

	if o.MaxLen > 0 && utf8.RuneCountInString(result) > o.MaxLen {
		head := string([]rune(result)[:o.MaxLen])
		if cut := strings.LastIndex(head, sep); cut > 0 {
			head = head[:cut]
		}
		result = strings.Trim(head, sep)
	}
	if utf8.RuneCountInString(result) < o.MinLen {
		return ""
	}
	return result
}

// Normalize is the one-call pipeline: optional FixMojibake, Clean, then
// optional Fold.
func Normalize(s string, opts ...NormalizeOptions) string {
	if s == "" {
		return ""
	}
	o := first(opts)
	if o.Mojibake {
		s = FixMojibake(s)
	}
	s = Clean(s, o.CleanOptions)
	if o.Fold || o.StripDiacritics {
		s = Fold(s, FoldOptions{Diacritics: o.StripDiacritics})
	}
	return s
}

// --- mojibake (spec 02 section 5) ---

const turkishLatin = "ÐĞÝİÞŞðğýıþş"

var cp1252High = [32]rune{
	0x20AC, -1, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021,
	0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, -1, 0x017D, -1,
	-1, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014,
	0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, -1, 0x017E, 0x0178,
}

// codepage builds the rune -> byte encoder for 0x80..0xFF of a single-byte
// charset; high overrides 0x80..0x9F, turkish swaps the six Latin-5 letters.
func codepage(high *[32]rune, turkish bool, undefined ...byte) map[rune]byte {
	m := make(map[rune]byte, 128)
	for b := 0x80; b <= 0xFF; b++ {
		r := rune(b)
		if high != nil && b < 0xA0 {
			r = high[b-0x80]
		}
		if r >= 0 {
			m[r] = byte(b)
		}
	}
	if turkish {
		pairs := []rune(turkishLatin)
		for i := 0; i < len(pairs); i += 2 {
			b := m[pairs[i]]
			delete(m, pairs[i])
			m[pairs[i+1]] = b
		}
	}
	for _, b := range undefined {
		for r, v := range m {
			if v == b {
				delete(m, r)
			}
		}
	}
	return m
}

// Tried in this order: latin-1, cp1252, cp1254, iso-8859-9.
var mojiEncodings = []map[rune]byte{
	codepage(nil, false),
	codepage(&cp1252High, false),
	codepage(&cp1252High, true, 0x8E, 0x9E),
	codepage(nil, true),
}

func encode(s string, enc map[rune]byte) ([]byte, bool) {
	out := make([]byte, 0, len(s))
	for _, r := range s {
		if r < 0x80 {
			out = append(out, byte(r))
			continue
		}
		b, ok := enc[r]
		if !ok {
			return nil, false
		}
		out = append(out, b)
	}
	return out, true
}

func mojiScore(s string) int {
	n := 0
	for _, r := range s {
		if (r >= 0x80 && r <= 0x9f) || strings.ContainsRune("ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö", r) {
			n++
		}
	}
	return n
}

func decodable(r rune) bool {
	if r < 0x80 {
		return true
	}
	for _, enc := range mojiEncodings {
		if _, ok := enc[r]; ok {
			return true
		}
	}
	return false
}

func repairSegment(seg string) string {
	best, bestScore := seg, mojiScore(seg)
	for _, enc := range mojiEncodings {
		raw, ok := encode(seg, enc)
		if !ok || !utf8.Valid(raw) {
			continue
		}
		if score := mojiScore(string(raw)); score < bestScore {
			best, bestScore = string(raw), score
		}
	}
	return best
}

func repairPass(s string) string {
	var out, seg strings.Builder
	for _, r := range s {
		if decodable(r) {
			seg.WriteRune(r)
			continue
		}
		if seg.Len() > 0 {
			out.WriteString(repairSegment(seg.String()))
			seg.Reset()
		}
		out.WriteRune(r)
	}
	if seg.Len() > 0 {
		out.WriteString(repairSegment(seg.String()))
	}
	return out.String()
}

// FixMojibake undoes UTF-8 text that was decoded as latin-1, cp1252, cp1254 or
// iso-8859-9. A repair is kept only when the mojibake score strictly drops, so
// the function is idempotent.
func FixMojibake(s string) string {
	for i := 0; i < 2 && s != ""; i++ {
		c := repairPass(s)
		if c == s {
			break
		}
		s = c
	}
	return s
}
