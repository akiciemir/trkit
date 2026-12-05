// Package trkit is Turkish text hygiene for programmers: Turkish-aware casing,
// cleaning, ASCII folding, slugs, mojibake repair, noun suffixes and search keys.
//
// It implements trkit spec 1.0.0 against Unicode 16.0.0 and has no dependencies
// outside the standard library. Every function is pure and returns "" for "".
//
//	trkit.Lower("ISPARTA")              // "ısparta"
//	trkit.Title("ankara'nın kitapları") // "Ankara'nın Kitapları"
//	trkit.Slug("Çığlık Şöleni 2026!")   // "ciglik-soleni-2026"
package trkit

const specVersion = "1.0.0"

// SpecVersion is the trkit specification version this port implements.
func SpecVersion() string { return specVersion }

// UnicodeVersion is the version of the embedded Unicode tables.
func UnicodeVersion() string { return tables().Version }
