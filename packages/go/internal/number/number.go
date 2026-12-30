// Package number reads number text the way the suffix rules and the
// conformance runner need it.
package number

import (
	"errors"
	"fmt"
	"regexp"
	"strconv"
	"strings"
	"unicode"
)

// Max is the largest absolute value that has a reading.
const Max = 999_999_999

// ErrRange marks a number beyond Max.
var ErrRange = errors.New("trkit: number out of range")

var (
	prefix  = regexp.MustCompile(`^[+-]?[0-9]+(?:[.,][0-9]+)*`)
	grouped = regexp.MustCompile(`^[+-]?[0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]+)?$`)
)

// Prefix returns the byte length of the number at the start of s, 0 if none.
func Prefix(s string) int { return len(prefix.FindString(s)) }

// Parse returns the signed whole part of s. Dots between groups of three are
// Turkish thousands separators: "1.234,5" is 1234.
func Parse(s string) (int, error) {
	text := strings.TrimFunc(s, func(r rune) bool { return unicode.IsSpace(r) || (r >= 0x1c && r <= 0x1f) })
	if text == "" || Prefix(text) != len(text) {
		return 0, fmt.Errorf("trkit: cannot read %q as a number", s)
	}
	if grouped.MatchString(text) {
		text = strings.ReplaceAll(text, ".", "")
	}
	if i := strings.IndexAny(text, ".,"); i >= 0 {
		text = text[:i]
	}
	n, err := strconv.Atoi(text)
	if err != nil || n > Max || n < -Max {
		return 0, fmt.Errorf("%w: Numwords supports 0..%d", ErrRange, Max)
	}
	return n, nil
}
