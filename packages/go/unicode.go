package trkit

import (
	"slices"
	"strconv"
	"strings"
	"sync"
)

// Go's standard library has no normaliser, so NFC/NFD run on the generated
// data/unicode/nfc.json tables plus the algorithmic Hangul branch.

type unicodeTables struct {
	Version string
	decomp  map[rune][]rune
	comp    map[[2]rune]rune
	ccc     map[rune]uint8
	lower   map[rune]rune
	upper   map[rune]rune
}

var tables = sync.OnceValue(func() *unicodeTables {
	var raw struct {
		Version   string          `json:"version"`
		Decompose map[rune][]rune `json:"decompose"`
		Compose   map[string]rune `json:"compose"`
		CCC       map[rune]uint8  `json:"ccc"`
		Lower     map[rune]rune   `json:"lower"`
		Upper     map[rune]rune   `json:"upper"`
	}
	mustLoadJSON("unicode/nfc.json", &raw)
	t := &unicodeTables{
		Version: raw.Version,
		decomp:  raw.Decompose,
		comp:    make(map[[2]rune]rune, len(raw.Compose)),
		ccc:     raw.CCC,
		lower:   raw.Lower,
		upper:   raw.Upper,
	}
	for k, v := range raw.Compose {
		a, b, ok := strings.Cut(k, ",")
		x, err1 := strconv.Atoi(a)
		y, err2 := strconv.Atoi(b)
		if !ok || err1 != nil || err2 != nil {
			panic("trkit: bad compose key in nfc.json: " + k)
		}
		t.comp[[2]rune{rune(x), rune(y)}] = v
	}
	return t
})

// Hangul syllable constants (Unicode section 3.12).
const (
	sBase  = 0xAC00
	lBase  = 0x1100
	vBase  = 0x1161
	tBase  = 0x11A7
	lCount = 19
	vCount = 21
	tCount = 28
	nCount = vCount * tCount
	sCount = lCount * nCount
)

func isASCII(s string) bool {
	for i := 0; i < len(s); i++ {
		if s[i] >= 0x80 {
			return false
		}
	}
	return true
}

func combiningClass(r rune) uint8 { return tables().ccc[r] }

func decomposeRune(dst []rune, r rune) []rune {
	if r >= sBase && r < sBase+sCount {
		i := r - sBase
		dst = append(dst, lBase+i/nCount, vBase+(i%nCount)/tCount)
		if t := i % tCount; t != 0 {
			dst = append(dst, tBase+t)
		}
		return dst
	}
	if d, ok := tables().decomp[r]; ok {
		for _, x := range d {
			dst = decomposeRune(dst, x)
		}
		return dst
	}
	return append(dst, r)
}

func nfdRunes(s string) []rune {
	out := make([]rune, 0, len(s))
	for _, r := range s {
		out = decomposeRune(out, r)
	}
	// canonical ordering: stable sort of every run of non-starters
	for i := 0; i < len(out); i++ {
		start := i
		for i < len(out) && combiningClass(out[i]) != 0 {
			i++
		}
		if i-start > 1 {
			slices.SortStableFunc(out[start:i], func(a, b rune) int {
				return int(combiningClass(a)) - int(combiningClass(b))
			})
		}
	}
	return out
}

func composePair(a, b rune) (rune, bool) {
	if a >= lBase && a < lBase+lCount && b >= vBase && b < vBase+vCount {
		return sBase + ((a-lBase)*vCount+(b-vBase))*tCount, true
	}
	if a >= sBase && a < sBase+sCount && (a-sBase)%tCount == 0 && b > tBase && b < tBase+tCount {
		return a + b - tBase, true
	}
	c, ok := tables().comp[[2]rune{a, b}]
	return c, ok
}

// NFD returns the canonical decomposition of s.
func NFD(s string) string {
	if isASCII(s) {
		return s
	}
	return string(nfdRunes(s))
}

// NFC returns the canonical composition of s.
func NFC(s string) string {
	if isASCII(s) {
		return s
	}
	d := nfdRunes(s)
	out := make([]rune, 0, len(d))
	starter := -1
	var lastCC uint8
	for _, r := range d {
		cc := combiningClass(r)
		if starter >= 0 && (len(out)-1 == starter || (lastCC != 0 && lastCC < cc)) {
			if c, ok := composePair(out[starter], r); ok {
				out[starter] = c
				continue
			}
		}
		if cc == 0 {
			starter = len(out)
		}
		lastCC = cc
		out = append(out, r)
	}
	return string(out)
}

func lowerRune(r rune) rune {
	if m, ok := tables().lower[r]; ok {
		return m
	}
	return r
}

func upperRune(r rune) rune {
	if m, ok := tables().upper[r]; ok {
		return m
	}
	return r
}
