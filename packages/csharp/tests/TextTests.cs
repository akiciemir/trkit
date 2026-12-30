using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Xunit;

namespace TrKit.Tests
{
    public class CaseTests
    {
        [Theory]
        [InlineData("ISPARTA", "ısparta")]
        [InlineData("IŞIK İSTANBUL", "ışık istanbul")]
        [InlineData("İ", "i")]
        [InlineData("I", "ı")]
        [InlineData("ΟΔΟΣ", "οδος")]
        [InlineData("", "")]
        public void Lower(string input, string expected) => Assert.Equal(expected, Text.Lower(input));

        [Theory]
        [InlineData("i̇", "İ")]
        [InlineData("ışık", "IŞIK")]
        [InlineData("istanbul", "İSTANBUL")]
        [InlineData("ı", "I")]
        [InlineData("straße", "STRASSE")]
        public void Upper(string input, string expected) => Assert.Equal(expected, Text.Upper(input));

        [Theory]
        [InlineData("ankara'nın kitapları", "Ankara'nın Kitapları")]
        [InlineData("ığdır", "Iğdır")]
        [InlineData("2026’da", "2026'da")]
        [InlineData("x²y", "X²y")]
        public void Title(string input, string expected) => Assert.Equal(expected, Text.Title(input));

        [Fact]
        public void NullThrows()
        {
            Assert.Throws<ArgumentNullException>(() => Text.Lower(null!));
            Assert.Throws<ArgumentNullException>(() => Text.Slug(null!));
        }

        [Fact]
        public void LoneSurrogatesDoNotThrow()
        {
            Assert.Equal("a\ud800ı", Text.Lower("A\ud800I"));
            Assert.Equal("\udc00", Text.Nfc("\udc00"));
        }
    }

    public class NormalizeTests
    {
        [Fact]
        public void Slug()
        {
            Assert.Equal("ciglik-soleni-2026", Text.Slug("Çığlık Şöleni 2026!"));
            Assert.Equal("istanbulda-yagmur", Text.Slug("İstanbul'da yağmur"));
            Assert.Equal("a_b", Text.Slug("a b", new SlugOptions { Sep = "_" }));
            Assert.Equal("uzun", Text.Slug("uzun başlık metni", new SlugOptions { MaxLen = 8 }));
            Assert.Equal("", Text.Slug("uzun", new SlugOptions { MaxLen = 0 }));
            Assert.Throws<ArgumentException>(() => Text.Slug("x", new SlugOptions { MaxLen = -1 }));
        }

        [Fact]
        public void FoldCleanNormalize()
        {
            Assert.Equal("isik", Text.Fold("IŞIK"));
            Assert.Equal("cafe", Text.Fold("café", diacritics: true));
            Assert.Equal("a b 'c' -", Text.Clean("  a ​b  ’c’ — "));
            Assert.Equal("isik", Text.Normalize(" IŞIK ", new NormalizeOptions { Fold = true }));
            Assert.Throws<ArgumentException>(() => Text.Clean("x", new CleanOptions { Form = "NFX" }));
            Assert.Equal("é", Text.Clean("é", new CleanOptions { Form = null }));
            Assert.Equal("é", Text.Clean("é"));
        }

        [Fact]
        public void Mojibake()
        {
            Assert.Equal("ç", Text.FixMojibake("Ã§"));
            var cp1254 = CodePagesEncodingProvider.Instance.GetEncoding(1254)!;
            Assert.Equal("çalışma", Text.FixMojibake(cp1254.GetString(Encoding.UTF8.GetBytes("çalışma"))));
            Assert.Equal("Türkçe", Text.Normalize("TÃ¼rkÃ§e", new NormalizeOptions { Mojibake = true }));
        }

        [Fact]
        public void TokenizeStemDeasciify()
        {
            Assert.Equal(
                new[] { new Token("İstanbul'da", 0, 11, "word"), new Token("1.000,50", 12, 20, "number"), new Token(".", 20, 21, "punct") },
                Text.Tokenize("İstanbul'da 1.000,50."));
            Assert.Equal(new[] { new Token("a", 0, 1, "word"), new Token("😀", 2, 3, "punct") }, Text.Tokenize("a 😀"));
            Assert.Equal("kitap", Text.Stem("KİTAPLARI"));
            Assert.Equal("", Text.Stem(""));
            Assert.Equal("a\uFFFEb", Text.Lower("A\uFFFEB"));
            Assert.Equal("köprü𝟎", Text.Stem("köprü𝟎E"));
            Assert.Equal("Öpüşmeği çağrıştıran çatırtılar.", Text.Deasciify("Opusmegi cagristiran catirtilar."));
            Assert.Equal("zaten Türkçe yazılmış", Text.Deasciify("zaten Türkçe yazılmış"));
        }
    }

    public class SuffixTests
    {
        [Theory]
        [InlineData("kitap", "acc", "kitabı")]
        [InlineData("İstanbul", "gen", "İstanbul'un")]
        [InlineData("İstanbul", "acc", "İstanbul'u")]
        [InlineData("Ankara", "ablative", "Ankara'dan")]
        [InlineData("TBMM", "dat", "TBMM'ye")]
        [InlineData("NATO", "dat", "NATO'ya")]
        [InlineData("2026", "dat", "2026'ya")]
        [InlineData("çan", "acc", "çanı")]
        [InlineData("şu", "gen", "şunun")]
        [InlineData("su", "gen", "suyun")]
        [InlineData("örgü", "gen", "örgünün")]
        [InlineData("örgü", "dat", "örgüye")]
        [InlineData("örgü", "acc", "örgüyü")]
        [InlineData("örgü", "poss", "örgüsü")]
        [InlineData("araba", "ins", "arabayla")]
        [InlineData("Ankara", "eq", "Ankara'yla")]
        [InlineData("6", "ins", "6'yla")]
        [InlineData("ev", "ins", "evle")]
        [InlineData("Zonguldak", "gen", "Zonguldak'ın")]
        [InlineData("Kerkük", "dat", "Kerkük'e")]
        [InlineData("üç", "gen", "üçün")]
        [InlineData("kırk", "gen", "kırkın")]
        [InlineData("ok", "acc", "oku")]
        [InlineData("çelenk", "acc", "çelengi")]
        [InlineData("kepenk", "gen", "kepengin")]
        [InlineData("TÜİK", "acc", "TÜİK'i")]
        [InlineData("40", "gen", "40'ın")]
        [InlineData("YouTube", "gen", "YouTube'nin")]
        [InlineData("McDonald", "gen", "McDonald'ın")]
        [InlineData("İSTANBUL", "gen", "İSTANBUL'un")]
        [InlineData("TÜİK", "abl", "TÜİK'ten")]
        [InlineData("KİTAP", "acc", "KİTAP'ı")]
        [InlineData("Ahmet", "plur", "Ahmetler")]
        [InlineData("Türk", "plur", "Türkler")]
        [InlineData("TÜİK", "plur", "TÜİK'ler")]
        [InlineData("1980", "plur", "1980'ler")]
        [InlineData("NATO", "plur", "NATO'lar")]
        [InlineData("Ankara", "dim", "Ankara'sılar")]
        [InlineData("TÜİK", "dim", "TÜİK'iler")]
        [InlineData("6", "nom", "6")]
        [InlineData("TBMM", "nom", "TBMM")]
        [InlineData("3.14", "nom", "3.14")]
        [InlineData("1.000", "dat", "1.000'e")]
        [InlineData("1.234,5", "gen", "1.234,5'ün")]
        [InlineData("-5", "dat", "-5'e")]
        [InlineData("٤", "gen", "٤")]
        [InlineData("a\uFFFE", "plur", "a\uFFFElar")]
        [InlineData("ev", "çoğul", "evler")]
        public void Suffix(string word, string kind, string expected) => Assert.Equal(expected, Text.Suffix(word, kind));

        [Fact]
        public void KindsAndErrors()
        {
            Assert.Equal("Ankaradan", Text.Suffix("Ankara", SuffixKind.Abl, apostrophe: false));
            Assert.Equal(SuffixKind.Plur, SuffixKinds.Parse("çoğul"));
            Assert.Equal("acc", SuffixKind.Acc.Canonical());
            Assert.Contains("iyelik", SuffixKind.Poss.Aliases());
            Assert.Throws<ArgumentException>(() => Text.Suffix("x", "foo"));
            Assert.Throws<ArgumentNullException>(() => SuffixKinds.Parse(null!));
            Assert.Throws<ArgumentOutOfRangeException>(() => Text.Suffix("x", (SuffixKind)99));
        }

        [Fact]
        public void Numwords()
        {
            Assert.Equal("kırk beş", Text.Numwords(45));
            Assert.Equal("bin", Text.Numwords(1000));
            Assert.Equal("eksi yedi", Text.Numwords(-7));
            Assert.Equal("kırk beş", Text.Numwords("45,5"));
            Assert.Equal("eksi kırk beş", Text.Numwords("-45"));
            Assert.Equal("sıfır", Text.Numwords("-0"));
            Assert.Equal("eksi beş", Text.Numwords(" -5 "));
            Assert.Equal("bin", Text.Numwords("1.000"));
            Assert.Equal("bin iki yüz otuz dört", Text.Numwords("1.234,5"));
            Assert.Equal("bir", Text.Numwords("1.00"));
            Assert.Equal("beş", Text.Numwords("0000000000005"));
            foreach (string bad in new[] { "", "- 5", "--5", "1.", "1_000", "1e3" }) Assert.Throws<ArgumentException>(() => Text.Numwords(bad));
            Assert.Throws<ArgumentOutOfRangeException>(() => Text.Numwords("1.000.000.000"));
            Assert.Equal("kırk beş", Text.Numwords(45.9));
            Assert.Throws<ArgumentException>(() => Text.Numwords("٤"));
            Assert.Equal("dokuz yüz doksan dokuz milyon dokuz yüz doksan dokuz bin dokuz yüz doksan dokuz", Text.Numwords(999_999_999));
            Assert.Throws<ArgumentOutOfRangeException>(() => Text.Numwords(1_000_000_000L));
            Assert.Throws<ArgumentOutOfRangeException>(() => Text.Numwords(double.NaN));
            Assert.Throws<ArgumentException>(() => Text.Numwords("abc"));
        }
    }

    public class SearchAndDataTests
    {
        [Fact]
        public void Search()
        {
            Assert.Equal("isik", Text.SearchKey("IŞIK"));
            Assert.Equal("isik", Text.SearchKey("ışık"));
            Assert.Equal("istan", Text.StemF5("İstanbul"));
            Assert.Equal(new[] { new SearchToken("İstanbul'da", "istanbul'da", "istan") }, Text.SearchTokens("İstanbul'da"));
            var preset = Text.MeilisearchPreset();
            Assert.Equal(JsonSerializer.Serialize(preset), JsonSerializer.Serialize(Text.MeilisearchPreset()));
            Assert.Contains("ama", (List<string>)preset["stopWords"]);
        }

        private static string DataDir()
        {
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null; dir = dir.Parent)
            {
                string candidate = Path.Combine(dir.FullName, "data", "MANIFEST.json");
                if (File.Exists(candidate) && File.Exists(Path.Combine(dir.FullName, "src", "TrKit", "TrKit.csproj"))) return Path.Combine(dir.FullName, "data");
            }
            throw new DirectoryNotFoundException("packages/csharp/data");
        }

        private static string Sha256(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();

        [Fact]
        public void ManifestMatchesTheDataFiles()
        {
            string data = DataDir();
            byte[] manifestBytes = File.ReadAllBytes(Path.Combine(data, "MANIFEST.json"));
            var files = (IReadOnlyList<object?>)Text.DataManifest()["files"]!;
            Assert.Equal(4, files.Count);
            foreach (IReadOnlyDictionary<string, object?> f in files.Cast<IReadOnlyDictionary<string, object?>>())
            {
                byte[] bytes = File.ReadAllBytes(Path.Combine(data, (string)f["path"]!));
                Assert.Equal(f["sha256"], Sha256(bytes));
                Assert.Equal(f["bytes"], (long)bytes.Length);
            }
            string version = File.ReadAllText(Path.Combine(data, "VERSION"));
            Assert.Contains("manifest-sha256=" + Sha256(manifestBytes), version);
            Assert.Contains("spec=" + Text.SpecVersion(), version);
        }

        [Fact]
        public void Data()
        {
            Assert.Equal("çe", Text.Letters()["Ç"]);
            Assert.Equal("te be me me", Text.Abbreviations()["TBMM"]);
            Assert.Contains("ama", Text.Stopwords());
            Assert.Throws<NotSupportedException>(() => ((IDictionary<string, object?>)Text.Exceptions()).Add("x", 1));
            var merged = Text.LoadExceptions(new Dictionary<string, object?> { ["repair"] = new Dictionary<string, object?> { ["xx"] = "yy" } });
            var repair = (Dictionary<string, object?>)merged["repair"]!;
            Assert.Equal("yy", repair["xx"]);
            Assert.True(repair.ContainsKey("Ä±"));
            Assert.False(((IReadOnlyDictionary<string, object?>)Text.Exceptions()["repair"]!).ContainsKey("xx"));
            Assert.Equal("1.0.0", Text.SpecVersion());
            Assert.Matches(@"^1[5-9]\.\d\.0$", Text.UnicodeVersion());
        }
    }

    /// <summary>The P# properties of spec 01, 02, 03, 04 and 07 over a fixed-seed corpus.</summary>
    public class PropertyTests
    {
        private const string Alphabet = "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789 '-.,_​­’—İı̇ΣßǅⅧ²😀";
        private const string Turkish = "çğıöşüâîû";
        private static readonly string[] Atoms = Alphabet.EnumerateRunes().Select(r => r.ToString()).ToArray();

        public static IEnumerable<object[]> Corpus()
        {
            var rng = new Random(0xC0FFEE);
            foreach (string s in new[] { "", "I", "İ", "ı", "i", "ISPARTA", "İSTANBUL", "ışık" }) yield return new object[] { s };
            for (int k = 0; k < 400; k++)
            {
                var sb = new StringBuilder();
                int len = rng.Next(24);
                for (int j = 0; j < len; j++) sb.Append(Atoms[rng.Next(Atoms.Length)]);
                yield return new object[] { sb.ToString() };
            }
        }

        private static bool IsSpace(int c) =>
            c is >= 0x09 and <= 0x0d or >= 0x1c and <= 0x20 or 0x85 or 0xa0 or 0x1680 or >= 0x2000 and <= 0x200a or 0x2028 or 0x2029 or 0x202f or 0x205f or 0x3000;

        [Theory]
        [MemberData(nameof(Corpus))]
        public void Case(string s)
        {
            string lo = Text.Lower(s), up = Text.Upper(s), cf = Text.Casefold(s);
            Assert.Equal(lo, Text.Lower(lo));
            Assert.Equal(up, Text.Upper(up));
            Assert.Equal(cf, Text.Casefold(cf));
            Assert.Equal(up, Text.Upper(lo));
            Assert.Equal(Text.Title(s), Text.Title(Text.Title(s)));
            Assert.DoesNotContain('̇', up);
        }

        [Theory]
        [MemberData(nameof(Corpus))]
        public void Normalize(string s)
        {
            string cl = Text.Clean(s), fo = Text.Fold(s), sl = Text.Slug(s);
            Assert.Equal(cl, Text.Clean(cl));
            Assert.Equal(fo, Text.Fold(fo));
            Assert.Equal(sl, Text.Slug(sl));
            Assert.True(sl.All(c => c < 0x80));
            Assert.DoesNotContain(fo + sl, c => Turkish.IndexOf(c) >= 0);
            Assert.Equal(fo, Text.Casefold(s));
            string once = Text.FixMojibake(s);
            Assert.Equal(once, Text.FixMojibake(once));
        }

        [Theory]
        [MemberData(nameof(Corpus))]
        public void Search(string s)
        {
            string key = Text.SearchKey(s), stem = Text.StemF5(s);
            Assert.Equal(key, Text.SearchKey(key));
            Assert.DoesNotContain(key, c => Turkish.IndexOf(c) >= 0);
            Assert.Equal(stem, Text.StemF5(stem));
        }

        [Theory]
        [MemberData(nameof(Corpus))]
        public void Tokenize(string s)
        {
            int[] cps = s.EnumerateRunes().Select(r => r.Value).ToArray();
            var covered = new bool[cps.Length];
            int last = 0;
            foreach (Token t in Text.Tokenize(s))
            {
                Assert.Equal(t.Text, string.Concat(cps.Skip(t.Start).Take(t.End - t.Start).Select(char.ConvertFromUtf32)));
                Assert.True(t.Start >= last && t.End > t.Start);
                Assert.True(t.Kind != "punct" || t.End - t.Start == 1);
                for (int k = t.Start; k < t.End; k++) covered[k] = true;
                last = t.End;
            }
            for (int k = 0; k < cps.Length; k++)
            {
                Assert.True(covered[k] || IsSpace(cps[k]) || System.Globalization.CharUnicodeInfo.GetUnicodeCategory(cps[k]) == System.Globalization.UnicodeCategory.Format);
            }
            string de = Text.Deasciify(s);
            Assert.Equal(s.Length, de.Length);
            for (int k = 0; k < s.Length; k++) Assert.True(s[k] == de[k] || "cgiosuCGIOSU".IndexOf(s[k]) >= 0);
        }

        [Theory]
        [MemberData(nameof(Corpus))]
        public void Suffix(string s)
        {
            string word = new string(s.Where(char.IsLetter).ToArray());
            if (word.Length == 0) return;
            foreach (SuffixKind k in Enum.GetValues<SuffixKind>())
            {
                string a = Text.Suffix(word, k);
                Assert.NotEqual("", a);
                Assert.Equal(a, Text.Suffix(word, k));
            }
        }

        [Fact]
        public void ParallelCallsAgree()
        {
            string[] inputs = Corpus().Select(o => (string)o[0]).ToArray();
            string[] serial = inputs.Select(x => Text.Stem(x) + "|" + Text.Deasciify(x) + "|" + Text.Slug(x)).ToArray();
            string[] parallel = inputs.AsParallel().AsOrdered().Select(x => Text.Stem(x) + "|" + Text.Deasciify(x) + "|" + Text.Slug(x)).ToArray();
            Assert.Equal(serial, parallel);
        }
    }
}
