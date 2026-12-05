package trkit

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"io/fs"
	"os"
	"strings"
	"testing"
)

// TestDataManifest pins the embedded TOML sources to MANIFEST.json (spec 05
// section 2) and, when the repository is around, the package copy to the root.
func TestDataManifest(t *testing.T) {
	m := DataManifest()
	if m.Spec != SpecVersion() || m.Unicode != UnicodeVersion() {
		t.Fatalf("manifest spec/unicode %s/%s, port %s/%s", m.Spec, m.Unicode, SpecVersion(), UnicodeVersion())
	}
	if len(m.Files) != 4 {
		t.Fatalf("manifest lists %d files, want 4", len(m.Files))
	}
	for _, f := range m.Files {
		b, err := fs.ReadFile(DataFS(), DataPath()+"/"+f.Path)
		if err != nil {
			t.Fatal(err)
		}
		sum := sha256.Sum256(b)
		if hex.EncodeToString(sum[:]) != f.SHA256 || int64(len(b)) != f.Bytes {
			t.Errorf("%s does not match MANIFEST.json", f.Path)
		}
	}

	raw, _ := fs.ReadFile(DataFS(), DataPath()+"/MANIFEST.json")
	version, _ := fs.ReadFile(DataFS(), DataPath()+"/VERSION")
	sum := sha256.Sum256(raw)
	if !strings.Contains(string(version), "manifest-sha256="+hex.EncodeToString(sum[:])) {
		t.Error("VERSION manifest-sha256 does not match MANIFEST.json")
	}

	root, err := os.ReadFile("../../data/MANIFEST.json")
	if err != nil {
		t.Skip("repository data/ not found; package copy checked only")
	}
	if !bytes.Equal(root, raw) {
		t.Error("packages/go/data is out of date: run python -X utf8 tools/sync_data.py go")
	}
}

func TestDataAccessors(t *testing.T) {
	if Abbreviations()["TBMM"] != "tebe emme emme" {
		t.Error("Abbreviations TBMM")
	}
	if Letters()["Ç"] != "çe" {
		t.Error("Letters Ç")
	}
	if sw := Stopwords(); len(sw) == 0 || sw[0] != "acaba" {
		t.Error("Stopwords")
	}
	e := Exceptions()
	if e.Words["kitap"] == nil && len(e.Words) == 0 {
		t.Error("Exceptions empty")
	}
	e.Words["ad"]["acc"] = "mutated"
	if Exceptions().Words["ad"]["acc"] == "mutated" {
		t.Error("Exceptions shares state with callers")
	}
	merged := LoadExceptions(ExceptionTable{
		Words:       map[string]map[string]string{"zzz": {"acc": "zzzı"}},
		DoubleFinal: map[string]string{"hak": "haklar"},
	})
	if merged.Words["zzz"]["acc"] != "zzzı" || merged.Words["ad"] == nil || merged.DoubleFinal["oğul"] == "" {
		t.Error("LoadExceptions merge")
	}
	if _, ok := exceptionsCache().Words["zzz"]; ok {
		t.Error("LoadExceptions changed the packaged table")
	}
}
