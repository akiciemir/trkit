package trkit

import (
	"unicode"
)

// TokenKind classifies a Token: word, number or punct.
type TokenKind string

// Token kinds.
const (
	TokenWord   TokenKind = "word"
	TokenNumber TokenKind = "number"
	TokenPunct  TokenKind = "punct"
)

// TokenizeToken is one piece of input: Start/End are code-point offsets into the
// original string, s[Start:End] == Text in runes.
type TokenizeToken struct {
	Text  string
	Start int
	End   int
	Kind  TokenKind
}

func inRun(r rune) bool {
	return unicode.IsLetter(r) || unicode.IsMark(r) || unicode.IsNumber(r) || unicode.Is(unicode.Cf, r)
}

func inCatLMN(r rune) bool { return unicode.IsLetter(r) || unicode.IsMark(r) || unicode.IsNumber(r) }

// Tokenize splits s into word, number and punctuation tokens (spec 07).
// Input is not modified; offsets are code-point positions. Trailing
// format characters (Cf) stay outside tokens; "." and "," inside a number
// between two digits join it; an apostrophe between two letter/number
// runes joins the run; a token is "word" if its head (before the first
// apostrophe) contains a letter, else "number".
func Tokenize(s string) []TokenizeToken {
	rs := []rune(s)
	n := len(rs)
	var out []TokenizeToken
	i := 0
	for i < n {
		c := rs[i]
		if isPySpace(c) || unicode.Is(unicode.Cf, c) {
			i++
			continue
		}
		if !inRun(c) {
			out = append(out, TokenizeToken{Text: string(c), Start: i, End: i + 1, Kind: TokenPunct})
			i++
			continue
		}
		j := i + 1
		for j < n {
			c := rs[j]
			nxtOK := j+1 < n
			var nxt rune
			if nxtOK {
				nxt = rs[j+1]
			}
			numberSep := (c == '.' || c == ',') && unicode.Is(unicode.Nd, rs[j-1]) && nxtOK && unicode.Is(unicode.Nd, nxt)
			joiner := isApostrophe(c) && inCatLMN(rs[j-1]) && nxtOK && inCatLMN(nxt)
			if !(inRun(c) || numberSep || joiner) {
				break
			}
			j++
		}
		for unicode.Is(unicode.Cf, rs[j-1]) {
			j--
		}
		run := rs[i:j]
		kind := TokenNumber
		head := run
		for k, ch := range run {
			if isApostrophe(ch) {
				head = run[:k]
				break
			}
		}
		for _, ch := range head {
			if unicode.IsLetter(ch) {
				kind = TokenWord
				break
			}
		}
		out = append(out, TokenizeToken{Text: string(run), Start: i, End: j, Kind: kind})
		i = j
	}
	return out
}
