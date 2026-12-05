// Command conformance runs the shared trkit vectors against the Go port.
//
//	go run ./cmd/conformance [--data dir] [--module name] [--json] [--quiet]
//
// Without --data the vectors embedded in the package are used. Exit codes
// (spec 06 section 3): 0 all records matched or were xfail, 1 at least one
// real mismatch, 2 a vector file could not be read or failed validation.
package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io/fs"
	"os"
	"path"
	"reflect"
	"sort"
	"strconv"
	"strings"

	trkit "github.com/akiciemir/trkit/packages/go"
)

type vectorError struct{ msg string }

func (e vectorError) Error() string { return e.msg }

func fail(format string, args ...any) error { return vectorError{fmt.Sprintf(format, args...)} }

type options struct {
	Form           json.RawMessage `json:"form"`
	CollapseSpaces *bool           `json:"collapse_spaces"`
	Trim           *bool           `json:"trim"`
	Directions     bool            `json:"directions"`
	KeepZWNJ       bool            `json:"keep_zwnj"`
	Diacritics     bool            `json:"diacritics"`
	Sep            string          `json:"sep"`
	Keep           string          `json:"keep"`
	MaxLen         *int            `json:"max_len"`
	MinLen         *int            `json:"min_len"`
	Mojibake       bool            `json:"mojibake"`
	Fold           bool            `json:"fold"`
	StripDiacritic bool            `json:"strip_diacritics"`
	Apostrophe     *bool           `json:"apostrophe"`
}

func (o options) clean() (trkit.CleanOptions, error) {
	c := trkit.CleanOptions{
		NoCollapse: o.CollapseSpaces != nil && !*o.CollapseSpaces,
		NoTrim:     o.Trim != nil && !*o.Trim,
		Directions: o.Directions,
		KeepZWNJ:   o.KeepZWNJ,
	}
	switch string(o.Form) {
	case "":
	case "null":
		c.Form = trkit.FormNone
	case `"NFC"`, `"NFD"`:
		c.Form = trkit.Form(strings.Trim(string(o.Form), `"`))
	default:
		return c, fmt.Errorf("form %s is not supported by the Go port", o.Form)
	}
	return c, nil
}

type fn func(in any, o options) (any, error)

func str(f func(string) string) fn {
	return func(in any, _ options) (any, error) {
		s, ok := in.(string)
		if !ok {
			return nil, fmt.Errorf("input must be a string")
		}
		return f(s), nil
	}
}

func withClean(f func(string, trkit.CleanOptions) string) fn {
	return func(in any, o options) (any, error) {
		s, ok := in.(string)
		if !ok {
			return nil, fmt.Errorf("input must be a string")
		}
		c, err := o.clean()
		if err != nil {
			return nil, err
		}
		return f(s, c), nil
	}
}

var functions = map[string]fn{
	"lower":        str(trkit.Lower),
	"upper":        str(trkit.Upper),
	"title":        str(trkit.Title),
	"nfc":          str(trkit.NFC),
	"nfd":          str(trkit.NFD),
	"fix_mojibake": str(trkit.FixMojibake),
	"search_key":   str(trkit.SearchKey),
	"stem_f5":      str(trkit.StemF5),
	"casefold": func(in any, o options) (any, error) {
		return str(func(s string) string { return trkit.Casefold(s, trkit.FoldOptions{Diacritics: o.Diacritics}) })(in, o)
	},
	"fold": func(in any, o options) (any, error) {
		return str(func(s string) string { return trkit.Fold(s, trkit.FoldOptions{Diacritics: o.Diacritics}) })(in, o)
	},
	"clean": withClean(func(s string, c trkit.CleanOptions) string { return trkit.Clean(s, c) }),
	"normalize": func(in any, o options) (any, error) {
		return withClean(func(s string, c trkit.CleanOptions) string {
			return trkit.Normalize(s, trkit.NormalizeOptions{CleanOptions: c, Mojibake: o.Mojibake, Fold: o.Fold, StripDiacritics: o.StripDiacritic})
		})(in, o)
	},
	"slug": func(in any, o options) (any, error) {
		return withClean(func(s string, c trkit.CleanOptions) string {
			so := trkit.SlugOptions{CleanOptions: c, Sep: o.Sep, Keep: o.Keep}
			if o.MaxLen != nil {
				so.MaxLen = *o.MaxLen
			}
			if o.MinLen != nil {
				so.MinLen = *o.MinLen
			}
			return trkit.Slug(s, so)
		})(in, o)
	},
	"suffix": func(in any, o options) (any, error) {
		pair, ok := in.([]any)
		if !ok || len(pair) != 2 {
			return nil, fmt.Errorf("suffix input must be [word, kind]")
		}
		word, ok1 := pair[0].(string)
		kind, ok2 := pair[1].(string)
		if !ok1 || !ok2 {
			return nil, fmt.Errorf("suffix input must be [word, kind]")
		}
		return trkit.Suffix(word, trkit.SuffixKind(kind), trkit.SuffixOptions{NoApostrophe: o.Apostrophe != nil && !*o.Apostrophe})
	},
	"numwords": func(in any, _ options) (any, error) {
		switch v := in.(type) {
		case float64:
			return trkit.Numwords(int(v))
		case string:
			// a string is read as its whole part, like the reference port
			head := strings.TrimLeft(strings.TrimSpace(v), "+-")
			head, _, _ = strings.Cut(head, ",")
			head, _, _ = strings.Cut(head, ".")
			n, err := strconv.Atoi(head)
			if err != nil {
				return nil, err
			}
			return trkit.Numwords(n)
		}
		return nil, fmt.Errorf("numwords input must be a number or string")
	},
	"search_tokens": func(in any, o options) (any, error) {
		s, ok := in.(string)
		if !ok {
			return nil, fmt.Errorf("input must be a string")
		}
		out := [][]string{}
		for _, t := range trkit.SearchTokens(s) {
			out = append(out, []string{t.Display, t.Key, t.Stem})
		}
		return out, nil
	},
	"meilisearch_preset": func(any, options) (any, error) { return trkit.MeilisearchPreset(), nil },
	"tokenize": func(in any, _ options) (any, error) {
		s, ok := in.(string)
		if !ok {
			return nil, fmt.Errorf("input must be a string")
		}
		toks := trkit.Tokenize(s)
		out := make([][]any, 0, len(toks))
		for _, t := range toks {
			out = append(out, []any{t.Text, t.Start, t.End, string(t.Kind)})
		}
		return out, nil
	},
	"stem":      str(trkit.Stem),
	"deasciify": str(trkit.Deasciify),
}

type mismatch struct {
	Index    int    `json:"index"`
	Fn       string `json:"fn"`
	In       any    `json:"in"`
	Expected any    `json:"expected"`
	Actual   any    `json:"actual"`
	Note     string `json:"note"`
}

type report struct {
	Module     string     `json:"module"`
	File       string     `json:"file"`
	Total      int        `json:"total"`
	Passed     int        `json:"passed"`
	Failed     int        `json:"failed"`
	Xfail      int        `json:"xfail"`
	Mismatches []mismatch `json:"mismatches"`
}

// normalise turns a Go value into the shape encoding/json decodes into any.
func normalise(v any) any {
	b, err := json.Marshal(v)
	if err != nil {
		return fmt.Sprintf("unencodable: %v", err)
	}
	var out any
	_ = json.Unmarshal(b, &out)
	return out
}

func decode(raw json.RawMessage) any {
	var v any
	_ = json.Unmarshal(raw, &v)
	return v
}

func runFile(fsys fs.FS, name string) (report, error) {
	b, err := fs.ReadFile(fsys, name)
	if err != nil {
		return report{}, fail("%s: %v", name, err)
	}
	var doc struct {
		Spec    *string                      `json:"spec"`
		Unicode *string                      `json:"unicode"`
		Module  *string                      `json:"module"`
		Cases   []map[string]json.RawMessage `json:"cases"`
	}
	if err := json.Unmarshal(b, &doc); err != nil {
		return report{}, fail("%s: %v", name, err)
	}
	if doc.Spec == nil || doc.Unicode == nil || doc.Module == nil || doc.Cases == nil {
		return report{}, fail("%s: missing spec, unicode, module or cases", name)
	}
	if *doc.Spec != trkit.SpecVersion() {
		return report{}, fail("%s: spec %s != port %s", name, *doc.Spec, trkit.SpecVersion())
	}
	if len(doc.Cases) == 0 {
		return report{}, fail("%s: 'cases' must be a non-empty list", name)
	}

	r := report{Module: *doc.Module, File: path.Base(name), Total: len(doc.Cases), Mismatches: []mismatch{}}
	for i, c := range doc.Cases {
		index := i + 1
		var fnName, note string
		var xfail bool
		rawIn, okIn := c["in"]
		rawOut, okOut := c["out"]
		if json.Unmarshal(c["fn"], &fnName) != nil || !okIn || !okOut {
			return report{}, fail("%s: case #%d missing fn, in or out", name, index)
		}
		_ = json.Unmarshal(c["note"], &note)
		_ = json.Unmarshal(c["xfail"], &xfail)
		f, ok := functions[fnName]
		if !ok {
			return report{}, fail("%s: unknown fn %q", name, fnName)
		}
		var o options
		if opts := c["opts"]; len(opts) > 0 && string(opts) != "null" {
			dec := json.NewDecoder(bytes.NewReader(opts))
			dec.DisallowUnknownFields()
			if err := dec.Decode(&o); err != nil {
				return report{}, fail("%s: case #%d opts: %v", name, index, err)
			}
		}
		in, expected := decode(rawIn), decode(rawOut)
		got, err := f(in, o)
		var actual any
		if err != nil {
			actual = "error: " + err.Error()
		} else {
			actual = normalise(got)
		}
		if reflect.DeepEqual(actual, expected) {
			r.Passed++
			continue
		}
		if xfail {
			r.Xfail++
			continue
		}
		r.Mismatches = append(r.Mismatches, mismatch{index, fnName, in, expected, actual, note})
	}
	r.Failed = len(r.Mismatches)
	return r, nil
}

type moduleList []string

func (m *moduleList) String() string     { return strings.Join(*m, ",") }
func (m *moduleList) Set(v string) error { *m = append(*m, v); return nil }

func main() { os.Exit(run()) }

func run() int {
	var modules moduleList
	data := flag.String("data", "", "directory holding vectors/*.json (default: the embedded copy)")
	asJSON := flag.Bool("json", false, "print a JSON report")
	quiet := flag.Bool("quiet", false, "print nothing, only set the exit code")
	flag.Var(&modules, "module", "limit to a vector file stem, e.g. case (repeatable)")
	flag.Parse()

	var fsys fs.FS
	if *data == "" {
		fsys, _ = fs.Sub(trkit.DataFS(), trkit.DataPath())
	} else {
		if st, err := os.Stat(*data); err != nil || !st.IsDir() {
			fmt.Fprintf(os.Stderr, "data directory not found: %s\n", *data)
			return 2
		}
		fsys = os.DirFS(*data)
	}

	names, _ := fs.Glob(fsys, "vectors/*.json")
	// suffix.corpus.json is repo-only (PLAN §10), not a conformance vector
	var keep []string
	for _, n := range names {
		if path.Base(n) != "suffix.corpus.json" {
			keep = append(keep, n)
		}
	}
	names = keep
	sort.Strings(names)
	if len(modules) > 0 {
		var keep []string
		for _, n := range names {
			for _, m := range modules {
				if strings.TrimSuffix(path.Base(n), ".json") == m {
					keep = append(keep, n)
				}
			}
		}
		names = keep
	}
	if len(names) == 0 {
		fmt.Fprintln(os.Stderr, "no vector files selected")
		return 2
	}

	var reports []report
	for _, n := range names {
		r, err := runFile(fsys, n)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			return 2
		}
		reports = append(reports, r)
	}

	total, failed, xfail := 0, 0, 0
	for _, r := range reports {
		total += r.Total
		failed += r.Failed
		xfail += r.Xfail
	}

	switch {
	case *asJSON:
		enc := json.NewEncoder(os.Stdout)
		enc.SetEscapeHTML(false)
		enc.SetIndent("", "  ")
		_ = enc.Encode(map[string]any{
			"spec": trkit.SpecVersion(), "unicode": trkit.UnicodeVersion(),
			"total": total, "passed": total - failed, "failed": failed, "xfail": xfail,
			"files": reports,
		})
	case !*quiet:
		for _, r := range reports {
			status := "PASS"
			if r.Failed > 0 {
				status = "FAIL"
			}
			line := fmt.Sprintf("%s %s %d/%d", status, r.File, r.Passed, r.Total)
			if r.Xfail > 0 {
				line += fmt.Sprintf(" (%d xfail)", r.Xfail)
			}
			if r.Failed > 0 {
				line += fmt.Sprintf(" (%d mismatch)", r.Failed)
			}
			fmt.Println(line)
			for i, m := range r.Mismatches {
				if i == 20 {
					break
				}
				in, _ := json.Marshal(m.In)
				exp, _ := json.Marshal(m.Expected)
				got, _ := json.Marshal(m.Actual)
				fmt.Printf("  #%d  %s  in=%s expected=%s got=%s\n", m.Index, m.Fn, in, exp, got)
			}
		}
	}
	if failed > 0 {
		return 1
	}
	return 0
}
