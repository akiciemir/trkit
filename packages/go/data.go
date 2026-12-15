package trkit

import (
	"embed"
	"encoding/json"
	"fmt"
	"io/fs"
	"sync"
)

//go:embed data
var dataFS embed.FS

// Abuse guards from spec 05 section 8.
const (
	maxDataBytes = 2 * 1024 * 1024
	maxKeys      = 100_000
)

// DataFS is the embedded copy of the normative data directory.
func DataFS() fs.FS { return dataFS }

// DataPath is the root of the data files inside DataFS.
func DataPath() string { return "data" }

func mustLoadJSON(name string, v any) {
	b, err := dataFS.ReadFile("data/" + name)
	if err != nil {
		panic("trkit: missing data file: " + name)
	}
	if err := json.Unmarshal(b, v); err != nil {
		panic(fmt.Sprintf("trkit: %s: %v", name, err))
	}
}

// loadTable reads one of the four data tables (JSON export of the TOML source)
// and applies the spec 05 guards.
func loadTable(name string, v any) {
	b, err := dataFS.ReadFile("data/json/" + name)
	if err != nil {
		panic("trkit: missing data file: " + name)
	}
	if len(b) > maxDataBytes {
		panic(fmt.Sprintf("trkit: %s exceeds %d bytes (%d)", name, maxDataBytes, len(b)))
	}
	var doc map[string]json.RawMessage
	if err := json.Unmarshal(b, &doc); err != nil {
		panic(fmt.Sprintf("trkit: %s: %v", name, err))
	}
	if _, ok := doc["schema"]; !ok {
		panic("trkit: " + name + ": missing 'schema' field (version mismatch)")
	}
	keys := 0
	for _, raw := range doc {
		var section any
		_ = json.Unmarshal(raw, &section)
		switch x := section.(type) {
		case map[string]any:
			keys += len(x)
		case []any:
			keys += len(x)
		}
	}
	if keys > maxKeys {
		panic(fmt.Sprintf("trkit: %s: %d keys exceeds the %d limit", name, keys, maxKeys))
	}
	if err := json.Unmarshal(b, v); err != nil {
		panic(fmt.Sprintf("trkit: %s: %v", name, err))
	}
}

// ExceptionTable is data/exceptions.toml: dictionary words that override the
// suffix rules, plus the smaller rule tables.
type ExceptionTable struct {
	Schema          int                          `json:"schema"`
	Spec            string                       `json:"spec"`
	Words           map[string]map[string]string `json:"words"`
	SofteningExempt map[string][]string          `json:"softening_exempt"`
	NoBuffer        map[string][]string          `json:"no_buffer"`
	DoubleFinal     map[string]string            `json:"double_final"`
	Repair          map[string]string            `json:"repair"`
}

type abbrEntry struct {
	Reading string `json:"reading"`
	Suffix  string `json:"suffix"`
}

// UnmarshalJSON accepts a bare reading string or a {reading, suffix} table.
func (a *abbrEntry) UnmarshalJSON(b []byte) error {
	if len(b) > 0 && b[0] == '"' {
		return json.Unmarshal(b, &a.Reading)
	}
	type plain abbrEntry
	return json.Unmarshal(b, (*plain)(a))
}

func freshExceptions() ExceptionTable {
	var t ExceptionTable
	loadTable("exceptions.json", &t)
	return t
}

var exceptionsCache = sync.OnceValue(freshExceptions)

var abbrCache = sync.OnceValue(func() map[string]abbrEntry {
	var doc struct {
		Abbr map[string]abbrEntry `json:"abbr"`
	}
	loadTable("abbreviations.json", &doc)
	return doc.Abbr
})

var lettersCache = sync.OnceValue(func() map[string]string {
	var doc struct {
		Letter map[string]string `json:"letter"`
	}
	loadTable("letters.json", &doc)
	return doc.Letter
})

var stopwordsCache = sync.OnceValue(func() []string {
	var doc struct {
		List []string `json:"list"`
	}
	loadTable("stopwords.tr.json", &doc)
	return doc.List
})

// Exceptions returns a fresh copy of the exception table.
func Exceptions() ExceptionTable { return freshExceptions() }

// LoadExceptions returns a copy of the exception table with overrides merged
// in section by section. The packaged table used by Suffix is not changed.
func LoadExceptions(overrides ExceptionTable) ExceptionTable {
	t := freshExceptions()
	t.Words = merge(t.Words, overrides.Words)
	t.SofteningExempt = merge(t.SofteningExempt, overrides.SofteningExempt)
	t.NoBuffer = merge(t.NoBuffer, overrides.NoBuffer)
	t.DoubleFinal = merge(t.DoubleFinal, overrides.DoubleFinal)
	t.Repair = merge(t.Repair, overrides.Repair)
	return t
}

func merge[V any](dst, src map[string]V) map[string]V {
	if dst == nil && len(src) > 0 {
		dst = make(map[string]V, len(src))
	}
	for k, v := range src {
		dst[k] = v
	}
	return dst
}

// Abbreviations returns known abbreviation readings, e.g. TBMM -> "tebe emme emme".
func Abbreviations() map[string]string {
	out := make(map[string]string, len(abbrCache()))
	for k, v := range abbrCache() {
		out[k] = v.Reading
	}
	return out
}

// Letters returns Turkish letter names, e.g. Ç -> "çe".
func Letters() map[string]string {
	out := make(map[string]string, len(lettersCache()))
	for k, v := range lettersCache() {
		out[k] = v
	}
	return out
}

// Stopwords returns the search stopwords, stored already folded to ASCII.
func Stopwords() []string { return append([]string(nil), stopwordsCache()...) }

// Manifest is data/MANIFEST.json: the sha256 pin of every TOML source.
type Manifest struct {
	Spec      string         `json:"spec"`
	Unicode   string         `json:"unicode"`
	Generated string         `json:"generated"`
	Files     []ManifestFile `json:"files"`
}

// ManifestFile is one entry of Manifest.Files.
type ManifestFile struct {
	Path   string `json:"path"`
	SHA256 string `json:"sha256"`
	Bytes  int64  `json:"bytes"`
}

// DataManifest returns the parsed packaged MANIFEST.json.
func DataManifest() Manifest {
	var m Manifest
	mustLoadJSON("MANIFEST.json", &m)
	return m
}
