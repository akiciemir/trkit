package trkit

import (
	"strings"
	"unicode"
)

const dotAbove = '\u0307'

func isApostrophe(r rune) bool {
	switch r {
	case '\'', '\u2019', 'ʼ', '\u2018', '\u00b4', '`':
		return true
	}
	return false
}

// nfcTR is NFC plus the one composition NFC skips: U+0130 is a composition
// exclusion, so "i" + U+0307 is folded back to "İ" here.
func nfcTR(s string) string {
	return strings.ReplaceAll(NFC(s), "i\u0307", "İ")
}

// Lower maps I to ı and İ to i, every other rune through the Unicode
// lowercase table (with the Greek final sigma rule).
func Lower(s string) string {
	if s == "" {
		return ""
	}
	rs := []rune(nfcTR(s))
	var b strings.Builder
	for i, r := range rs {
		switch r {
		case 'I':
			r = 'ı'
		case 'İ':
			r = 'i'
		case dotAbove:
			continue
		case 'Σ':
			if finalSigma(rs, i) {
				r = 'ς'
			} else {
				r = 'σ'
			}
		default:
			r = lowerRune(r)
		}
		b.WriteRune(r)
	}
	// dropping U+0307 can expose a composable pair (spec 01 section 2.7)
	return NFC(b.String())
}

func isCased(r rune) bool {
	return unicode.In(r, unicode.Lu, unicode.Ll, unicode.Lt, unicode.Other_Lowercase, unicode.Other_Uppercase)
}

func isCaseIgnorable(r rune) bool {
	return unicode.In(r, unicode.Mn, unicode.Me, unicode.Cf, unicode.Lm, unicode.Sk) ||
		strings.ContainsRune("'.:\u00b7\u0387\u055f\u05f4\u2018\u2019\u2024\u2027\ufe13\ufe52\ufe55\uff07\uff0e\uff1a", r)
}

// finalSigma is Unicode's Final_Sigma condition for the capital sigma at rs[i].
func finalSigma(rs []rune, i int) bool {
	j := i - 1
	for j >= 0 && isCaseIgnorable(rs[j]) {
		j--
	}
	if j < 0 || !isCased(rs[j]) {
		return false
	}
	for j = i + 1; j < len(rs) && isCaseIgnorable(rs[j]); j++ {
	}
	return j == len(rs) || !isCased(rs[j])
}

// Upper maps i to İ and ı to I, every other rune through the full Unicode
// uppercase mapping (ß -> SS).
func Upper(s string) string {
	if s == "" {
		return ""
	}
	// spec 01 P4 holds by construction: Upper works on Lower's output
	var b strings.Builder
	for _, r := range Lower(s) {
		writeUpper(&b, r)
	}
	return NFC(b.String())
}

func writeUpper(b *strings.Builder, r rune) {
	switch r {
	case 'i':
		b.WriteRune('İ')
	case 'ı':
		b.WriteByte('I')
	default:
		if s, ok := specialUpper[r]; ok {
			b.WriteString(s)
		} else {
			b.WriteRune(upperRune(r))
		}
	}
}

// otherDigits are the non-Nd runes with Numeric_Type=Digit (superscripts,
// circled digits); Title treats them as digits like the reference port does.
var otherDigits = &unicode.RangeTable{
	R16: []unicode.Range16{
		{0xB2, 0xB3, 1}, {0xB9, 0xB9, 1}, {0x1369, 0x1371, 1}, {0x19DA, 0x19DA, 1},
		{0x2070, 0x2070, 1}, {0x2074, 0x2079, 1}, {0x2080, 0x2089, 1}, {0x2460, 0x2468, 1},
		{0x2474, 0x247C, 1}, {0x2488, 0x2490, 1}, {0x24EA, 0x24EA, 1}, {0x24F5, 0x24FD, 1},
		{0x24FF, 0x24FF, 1}, {0x2776, 0x277E, 1}, {0x2780, 0x2788, 1}, {0x278A, 0x2792, 1},
	},
	R32: []unicode.Range32{
		{0x10A40, 0x10A43, 1}, {0x10E60, 0x10E68, 1}, {0x11052, 0x1105A, 1}, {0x1F100, 0x1F10A, 1},
	},
	LatinOffset: 2,
}

// Title uppercases the first letter of each word, but never after an
// apostrophe or a digit: "ankara'nın kitapları" -> "Ankara'nın Kitapları".
// Every apostrophe variant is written as U+0027.
func Title(s string) string {
	if s == "" {
		return ""
	}
	var b strings.Builder
	atStart := true
	for _, r := range nfcTR(s) {
		switch {
		case isApostrophe(r):
			b.WriteByte('\'')
			atStart = false
		case r == dotAbove:
		case unicode.IsMark(r):
			b.WriteRune(r) // a combining mark belongs to the letter before it
		case !unicode.IsLetter(r):
			b.WriteRune(r)
			atStart = !unicode.IsDigit(r) && !unicode.Is(otherDigits, r)
		case atStart:
			writeUpper(&b, r)
			atStart = false
		default:
			b.WriteRune(r)
		}
	}
	return NFC(b.String())
}
