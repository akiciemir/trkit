package trkit

import "sync"

// deasciify restores Turkish letters in ASCII-typed text (spec 09).
// Deniz Yüret's decision-list method (turkish.el, MIT): each ASCII
// c/g/i/o/s/u or C/G/I/O/S/U is judged by patterns matching its context;
// Turkish letters already present are never changed. Length in code
// points is preserved; no other character is touched.

// toggle maps a candidate ASCII letter to its Turkish replacement.
var toggle = map[rune]rune{
	'c': 'ç', 'C': 'Ç',
	'g': 'ğ', 'G': 'Ğ',
	'i': 'ı', 'I': 'İ',
	'o': 'ö', 'O': 'Ö',
	's': 'ş', 'S': 'Ş',
	'u': 'ü', 'U': 'Ü',
}

// rightCtx maps a letter (ASCII + 12 Turkish) to lowercase ASCII.
var rightCtx = map[rune]byte{
	'ç': 'c', 'Ç': 'c', 'ğ': 'g', 'Ğ': 'g', 'ı': 'i', 'İ': 'i',
	'ö': 'o', 'Ö': 'o', 'ş': 's', 'Ş': 's', 'ü': 'u', 'Ü': 'u',
}

// leftCtx maps a letter to lowercase ASCII, Turkish letters to uppercase ASCII
// (note İ -> i, ı -> I); filled with ASCII letters below.
var leftCtx = map[rune]byte{
	'ç': 'C', 'Ç': 'C', 'ğ': 'G', 'Ğ': 'G', 'ı': 'I', 'İ': 'i',
	'ö': 'O', 'Ö': 'O', 'ş': 'S', 'Ş': 'S', 'ü': 'U', 'Ü': 'U',
}

func init() {
	for c := byte('A'); c <= 'Z'; c++ {
		rightCtx[rune(c)] = c + 32
		rightCtx[rune(c+32)] = c + 32
		leftCtx[rune(c)] = c + 32
		leftCtx[rune(c+32)] = c + 32
	}
}

type deasciifyTable struct {
	Schema      int                       `json:"schema"`
	ContextSize int                       `json:"context_size"`
	Patterns    map[string]map[string]int `json:"patterns"`
}

var deasciiTableCache = sync.OnceValue(func() deasciifyTable {
	var t deasciifyTable
	mustLoadJSON("json/deasciify.json", &t)
	return t
})

// contextFor builds the 2*size+1 context window for the letter at point:
// middle 'X'; right half lowercase ASCII from original text, stops at the
// first non-letter (leaving one space); left half from already-corrected
// text, Turkish letters uppercase ASCII, consecutive non-letters one space;
// fills with spaces.
func contextFor(chars []rune, point, size int) []byte {
	s := make([]byte, 2*size+1)
	for k := range s {
		s[k] = ' '
	}
	s[size] = 'X'
	i, index, space := size+1, point+1, false
	for i < len(s) && !space && index < len(chars) {
		if x, ok := rightCtx[chars[index]]; ok {
			s[i] = x
			space = false
		} else {
			space = true
		}
		i++
		index++
	}
	s = s[:i]
	i, index, space = size-1, point-1, false
	for i >= 0 && index >= 0 {
		if x, ok := leftCtx[chars[index]]; ok {
			s[i] = x
			i--
			space = false
		} else {
			if !space {
				i--
				space = true
			}
		}
		index--
	}
	return s
}

func abs(n int) int {
	if n < 0 {
		return -n
	}
	return n
}

// deasciiMatches applies the pattern list over every substring starting in
// the left half and ending in the right half; lowest |rank| wins, positive
// means the Turkish letter.
func deasciiMatches(liste map[string]int, ctx []byte, size int) bool {
	rank := 2 * len(liste)
	for start := 0; start <= size; start++ {
		for end := size + 1; end <= len(ctx); end++ {
			if r, ok := liste[string(ctx[start:end])]; ok && r != 0 && abs(r) < abs(rank) {
				rank = r
			}
		}
	}
	return rank > 0
}

// Deasciify restores Turkish letters in ASCII-typed text (spec 09).
func Deasciify(s string) string {
	t := deasciiTableCache()
	size := t.ContextSize
	chars := []rune(s)
	for i, c := range chars {
		to, ok := toggle[c]
		if !ok {
			continue
		}
		key := byte(c)
		if key >= 'A' && key <= 'Z' {
			key += 32
		}
		m := deasciiMatches(t.Patterns[string(key)], contextFor(chars, i, size), size)
		if m != (c == 'I') {
			chars[i] = to
		}
	}
	return string(chars)
}
