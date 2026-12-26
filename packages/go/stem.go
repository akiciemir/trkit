package trkit

import (
	snowball "github.com/akiciemir/trkit/packages/go/internal/snowball"
	turkish "github.com/akiciemir/trkit/packages/go/internal/turkish"
)

// Stem returns the Snowball Turkish stem (spec 08, Snowball 3.2.0) of one
// word, applied to its trkit-lowercased form; "" for "". Output is identical
// to libstemmer. A fresh stemmer is used per call.
func Stem(word string) string {
	if word == "" {
		return ""
	}
	env := snowball.NewEnv(Lower(word))
	turkish.Stem(env)
	return env.Current()
}
