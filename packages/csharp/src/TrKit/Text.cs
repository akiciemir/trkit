using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace TrKit
{
    /// <summary>
    /// Turkish text hygiene: casing, cleaning, folding, slugs, mojibake repair, noun suffixes,
    /// number readings, tokens, stems and search keys (trkit spec 1.0.0).
    /// </summary>
    /// <remarks>
    /// Every function is pure and thread-safe, returns "" for "" and throws
    /// <see cref="ArgumentException"/> for null or an invalid option.
    /// </remarks>
    public static partial class Text
    {
        internal const string SpecVersionString = "1.0.0";

        /// <summary>Unicode version the spec and the test vectors are written against.</summary>
        public const string SpecUnicodeVersion = "16.0.0";

        public const long MaxNumber = 999_999_999L;

        /// <summary>The apostrophe set <see cref="Title"/> collapses to U+0027 (spec 01 section 2.6).</summary>
        public const string Apostrophes = "'’ʼ‘´`";

        // ---------------------------------------------------------------- meta

        public static string SpecVersion() => SpecVersionString;

        /// <summary>Unicode version of the running .NET character tables.</summary>
        public static string UnicodeVersion() => Environment.Version.Major switch
        {
            >= 10 => "16.0.0",
            9 => "15.1.0",
            _ => "15.0.0",
        };

        // ---------------------------------------------------------------- case (spec 01)

        public static string Nfc(string s) => Uni.Normalize(Uni.Check(s, "nfc"), NormalizationForm.FormC);

        public static string Nfd(string s) => Uni.Normalize(Uni.Check(s, "nfd"), NormalizationForm.FormD);

        // NFC does not recompose i + U+0307 into U+0130, so do that one composition here.
        private static string NfcTr(string s) => Nfc(s).Replace("i̇", "İ", StringComparison.Ordinal);

        /// <summary><c>I → ı</c>, <c>İ → i</c>, everything else the standard lowercase.</summary>
        public static string Lower(string s)
        {
            if (Uni.Check(s, "lower").Length == 0) return "";
            int[] cps = Uni.CodePoints(NfcTr(s).Replace('I', 'ı').Replace('İ', 'i'));
            var sb = new StringBuilder(s.Length);
            for (int i = 0; i < cps.Length; i++)
            {
                int c = cps[i];
                if (c == 0x03A3) sb.Append(FinalSigma(cps, i) ? 'ς' : 'σ');
                else if (c != 0x0307) sb.AppendCp(Uni.ToLower(c));
            }
            // dropping U+0307 can expose a composable pair (spec 01 section 2.7)
            return Nfc(sb.ToString());
        }

        private static bool FinalSigma(int[] cps, int i)
        {
            int j = i - 1;
            while (j >= 0 && Uni.IsCaseIgnorable(cps[j])) j--;
            if (j < 0 || !Uni.IsCased(cps[j])) return false;
            j = i + 1;
            while (j < cps.Length && Uni.IsCaseIgnorable(cps[j])) j++;
            return j == cps.Length || !Uni.IsCased(cps[j]);
        }

        /// <summary><c>i → İ</c>, <c>ı → I</c>, everything else the standard (full) uppercase.</summary>
        public static string Upper(string s)
        {
            if (Uni.Check(s, "upper").Length == 0) return "";
            // spec 01 P4 holds by construction: upper works on lower's output
            var sb = new StringBuilder(s.Length);
            foreach (int c in Uni.CodePoints(Lower(s))) AppendUpper(sb, c);
            return Nfc(sb.Replace("̇", "").ToString());
        }

        private static void AppendUpper(StringBuilder sb, int c)
        {
            if (c == 'i') sb.Append('İ');
            else if (c == 'ı') sb.Append('I');
            else if (SpecialCase.Upper.TryGetValue(c, out string? full)) sb.Append(full);
            else sb.AppendCp(Uni.ToUpper(c));
        }

        /// <summary>Title case that does not uppercase after an apostrophe or a digit: <c>ankara'nın → Ankara'nın</c>.</summary>
        public static string Title(string s)
        {
            if (Uni.Check(s, "title").Length == 0) return "";
            var sb = new StringBuilder(s.Length);
            bool atStart = true;
            foreach (int c in Uni.CodePoints(NfcTr(s)))
            {
                if (Uni.In(Apostrophes, c))
                {
                    sb.Append('\'');
                    atStart = false;
                }
                else if (c == 0x0307)
                {
                    continue;
                }
                else if (Uni.IsMark(c))
                {
                    sb.AppendCp(c); // a combining mark belongs to the letter before it
                }
                else if (!Uni.IsLetter(c))
                {
                    sb.AppendCp(c);
                    atStart = !Uni.IsDigit(c);
                }
                else if (atStart)
                {
                    AppendUpper(sb, c);
                    atStart = false;
                }
                else
                {
                    sb.AppendCp(c);
                }
            }
            return Nfc(sb.ToString());
        }

        /// <summary>Comparison key; identical to <see cref="Fold"/> by spec 02 section 3.1.</summary>
        public static string Casefold(string s, bool diacritics = false) => Fold(s, diacritics);

        // ---------------------------------------------------------------- normalize (spec 02)

        private const string ZeroWidth = "​‌‍﻿⁠";
        private const string DirectionChars = "‎‏‪‫‬‭‮⁦⁧⁨⁩";
        private const string PunctFrom = "’ʼ‘´`“”–—‒−";
        private const string PunctTo = "'''''\"\"----";
        private const string FoldFrom = "çğıöşüâîûéèñ";
        private const string FoldTo = "cgiosuaiueen";

        /// <summary>Strip invisible characters, unify punctuation and whitespace.</summary>
        public static string Clean(string s, CleanOptions? options = null)
        {
            if (Uni.Check(s, "clean").Length == 0) return "";
            CleanOptions o = options ?? CleanOptions.Default;
            NormalizationForm? form = ParseForm(o.Form);
            var kept = new StringBuilder(s.Length);
            foreach (int c in Uni.CodePoints(s))
            {
                if (o.Directions && Uni.In(DirectionChars, c)) continue;
                if (Uni.In(ZeroWidth, c) && !(o.KeepZwnj && c == 0x200c)) continue;
                if (c == 0x00ad) continue;
                kept.AppendCp(c);
            }
            s = kept.ToString();
            // The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
            if (form is { } f) s = Uni.Normalize(s, f);
            var sb = new StringBuilder(s.Length);
            foreach (int c in Uni.CodePoints(s))
            {
                int p = c < 0x10000 ? PunctFrom.IndexOf((char)c) : -1;
                if (p >= 0) sb.Append(PunctTo[p]);
                else if (Uni.IsSpace(c)) sb.Append(' ');
                else sb.AppendCp(c);
            }
            s = sb.ToString();
            if (o.CollapseSpaces) s = string.Join(" ", Uni.Split(s));
            if (o.Trim) s = Uni.Strip(s, Uni.IsSpace);
            return s;
        }

        private static NormalizationForm? ParseForm(string? form) => form switch
        {
            null or "" => null,
            "NFC" => NormalizationForm.FormC,
            "NFD" => NormalizationForm.FormD,
            "NFKC" => NormalizationForm.FormKC,
            "NFKD" => NormalizationForm.FormKD,
            _ => throw new ArgumentException("clean form must be NFC, NFD, NFKC, NFKD or null, got '" + form + "'", nameof(form)),
        };

        /// <summary>ASCII fold: <c>fold_map(lower(NFC(s)))</c>; <paramref name="diacritics"/> also drops Latin combining marks.</summary>
        public static string Fold(string s, bool diacritics = false)
        {
            s = Lower(Uni.Check(s, "fold"));
            if (s.Length == 0) return "";
            if (diacritics)
            {
                var sb = new StringBuilder(s.Length);
                foreach (int c in Uni.CodePoints(Nfd(s))) if (c < 0x0300 || c >= 0x0370) sb.AppendCp(c);
                s = sb.ToString();
            }
            // folding can expose a composable pair (û + U+0301, o + U+0308), so fold
            // again until nothing changes; a changing pass always composes, so it ends
            string out_ = FoldPass(s);
            for (string again = FoldPass(out_); again != out_; again = FoldPass(out_)) out_ = again;
            return out_;
        }

        private static string FoldPass(string s)
        {
            var sb = new StringBuilder(s.Length);
            foreach (char c in s)
            {
                int f = FoldFrom.IndexOf(c);
                sb.Append(f >= 0 ? FoldTo[f] : c);
            }
            return Nfc(sb.ToString());
        }

        /// <summary>URL/ID-safe key; apostrophes are dropped rather than turned into a separator.</summary>
        public static string Slug(string s, SlugOptions? options = null)
        {
            SlugOptions o = options ?? SlugOptions.Default;
            string sep = o.Sep ?? throw new ArgumentException("slug sep must not be null", nameof(options));
            string keep = o.Keep ?? "";
            if (o.MaxLen < 0) throw new ArgumentException("slug MaxLen must be >= 0", nameof(options));
            string folded = Fold(Clean(Uni.Check(s, "slug"), o.Clean ?? CleanOptions.Default));
            if (folded.Length == 0) return "";
            var sb = new StringBuilder(folded.Length);
            string? last = null;
            foreach (int c in Uni.CodePoints(folded))
            {
                bool kept = Uni.In(keep, c);
                if (c == '\'' && !kept) continue;
                string piece = c is >= 'a' and <= 'z' or >= '0' and <= '9' || kept ? Uni.Str(c) : sep;
                if (piece == sep && sep == last) continue;
                sb.Append(piece);
                last = piece;
            }
            bool InSep(int c) => Uni.In(sep, c);
            string result = Uni.Strip(sb.ToString(), InSep);
            if (o.MaxLen is int maxLen && Uni.Length(result) > maxLen)
            {
                int limit = Uni.Offset(result, maxLen);
                int cut = sep.Length == 0 ? limit
                    : sep.Length > limit ? -1
                    : result.LastIndexOf(sep, limit - 1, StringComparison.Ordinal);
                result = Uni.Strip(result.Substring(0, cut > 0 ? cut : limit), InSep);
            }
            return Uni.Length(result) >= o.MinLen ? result : "";
        }

        /// <summary>One-call pipeline: optional mojibake repair, clean, optional fold (spec 02 section 6).</summary>
        public static string Normalize(string s, NormalizeOptions? options = null)
        {
            if (Uni.Check(s, "normalize").Length == 0) return "";
            NormalizeOptions o = options ?? NormalizeOptions.Default;
            if (o.Mojibake) s = FixMojibake(s);
            s = Clean(s, o.Clean);
            if (o.Fold || o.StripDiacritics) s = Fold(s, o.StripDiacritics);
            return s;
        }

        // ---------------------------------------------------------------- suffix (spec 03)

        /// <summary><c>Suffix("kitap", SuffixKind.Acc) → "kitabı"</c>; <paramref name="apostrophe"/> false drops the apostrophe after proper nouns.</summary>
        public static string Suffix(string word, SuffixKind kind, bool apostrophe = true) => TrKit.Suffix.Apply(word, kind, apostrophe);

        /// <summary><paramref name="kind"/> accepts canonical names ("acc") and the aliases of spec 03 section 2.</summary>
        public static string Suffix(string word, string kind, bool apostrophe = true) =>
            TrKit.Suffix.Apply(word, SuffixKinds.Parse(kind), apostrophe);

        // ---------------------------------------------------------------- numbers (spec 03 section 9)

        private static readonly string[] Ones = { "sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz" };
        private static readonly string[] Tens = { "", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan" };

        /// <summary><c>Numwords(45) → "kırk beş"</c>; range -999999999..999999999.</summary>
        public static string Numwords(long n)
        {
            if (n > MaxNumber || n < -MaxNumber) throw OutOfRange(n.ToString(System.Globalization.CultureInfo.InvariantCulture));
            return n < 0 ? "eksi " + UnderBillion((int)-n) : UnderBillion((int)n);
        }

        /// <summary>Reads the whole part only: <c>45.9 → "kırk beş"</c>.</summary>
        public static string Numwords(double n)
        {
            if (double.IsNaN(n) || double.IsInfinity(n) || Math.Abs(n) >= 1e18) throw OutOfRange(n.ToString(System.Globalization.CultureInfo.InvariantCulture));
            return Numwords((long)n);
        }

        /// <summary>Reads the whole part of a numeric string; a leading sign is ignored (<c>"45,5" → "kırk beş"</c>).</summary>
        public static string Numwords(string n)
        {
            string head = Uni.Strip(Uni.Check(n, "numwords"), Uni.IsSpace);
            head = head.TrimStart('+', '-');
            int cut = head.IndexOfAny(new[] { ',', '.' });
            if (cut >= 0) head = head.Substring(0, cut);
            return Numwords(ParseDigits(Uni.Strip(head, Uni.IsSpace), n));
        }

        /// <summary>Optional sign then decimal digits of any script, as Java's BigInteger and Python's int read them.</summary>
        internal static long ParseDigits(string text, string original)
        {
            int i = 0;
            bool negative = false;
            if (text.Length > 0 && (text[0] == '+' || text[0] == '-'))
            {
                negative = text[0] == '-';
                i = 1;
            }
            int[] cps = Uni.CodePoints(text.Substring(i));
            if (cps.Length == 0) throw new ArgumentException("numwords() cannot read '" + original + "' as a number");
            long value = 0;
            foreach (int c in cps)
            {
                int d = Uni.IsNd(c) ? System.Globalization.CharUnicodeInfo.GetDecimalDigitValue(Uni.Str(c), 0) : -1;
                if (d < 0) throw new ArgumentException("numwords() cannot read '" + original + "' as a number");
                value = value * 10 + d;
                if (value > MaxNumber) throw OutOfRange(text);
            }
            return negative ? -value : value;
        }

        private static ArgumentOutOfRangeException OutOfRange(string n) =>
            new("n", "numwords() supports 0.." + MaxNumber + ", got " + n);

        private static string UnderBillion(int n)
        {
            int millions = n / 1_000_000, rest = n % 1_000_000;
            if (millions == 0) return UnderMillion(n);
            string head = UnderThousand(millions) + " milyon";
            return rest != 0 ? head + " " + UnderMillion(rest) : head;
        }

        private static string UnderMillion(int n)
        {
            int thousands = n / 1000, rest = n % 1000;
            if (thousands == 0) return UnderThousand(n);
            string head = thousands == 1 ? "bin" : UnderThousand(thousands) + " bin";
            return rest != 0 ? head + " " + UnderThousand(rest) : head;
        }

        private static string UnderThousand(int n)
        {
            int hundreds = n / 100, rest = n % 100;
            if (hundreds == 0) return UnderHundred(n);
            string head = hundreds == 1 ? "yüz" : Ones[hundreds] + " yüz";
            return rest != 0 ? head + " " + UnderHundred(rest) : head;
        }

        private static string UnderHundred(int n)
        {
            int tens = n / 10, ones = n % 10;
            if (tens == 0) return Ones[ones];
            return ones == 0 ? Tens[tens] : Tens[tens] + " " + Ones[ones];
        }

        // ---------------------------------------------------------------- search (spec 04)

        /// <summary><c>fold(lower(NFC(t)))</c>: pure ASCII lowercase for Turkish input, apostrophes kept.</summary>
        public static string SearchKey(string token)
        {
            if (Uni.Check(token, "searchKey").Length == 0) return "";
            return Fold(Lower(Nfc(token)));
        }

        /// <summary>First 5 code points of <see cref="SearchKey"/>; a cheap baseline, not a stemmer.</summary>
        public static string StemF5(string token)
        {
            string key = SearchKey(token);
            return Uni.Length(key) <= 5 ? key : key.Substring(0, Uni.Offset(key, 5));
        }

        /// <summary>Display, key and stem of every token; single-character tokens are dropped.</summary>
        public static IReadOnlyList<SearchToken> SearchTokens(string text)
        {
            var tokens = new List<SearchToken>();
            if (Uni.Check(text, "searchTokens").Length == 0) return tokens;
            var current = new StringBuilder();
            foreach (int c in Uni.CodePoints(Nfc(text)))
            {
                if (Uni.IsLetter(c) || Uni.IsNumeric(c) || Uni.In(Apostrophes, c))
                {
                    current.AppendCp(c);
                }
                else if (current.Length > 0)
                {
                    Emit(tokens, current.ToString());
                    current.Clear();
                }
            }
            if (current.Length > 0) Emit(tokens, current.ToString());
            return tokens;
        }

        private static void Emit(List<SearchToken> tokens, string raw)
        {
            string display = Uni.Strip(raw, c => Uni.In(Apostrophes, c));
            if (Uni.Length(display) <= 1) return;
            string key = SearchKey(display);
            tokens.Add(new SearchToken(display, key, StemF5(key)));
        }

        /// <summary>Settings ready to merge into a Meilisearch index (spec 04 section 5); a fresh mutable object each call.</summary>
        public static Dictionary<string, object> MeilisearchPreset() => new()
        {
            ["stopWords"] = new List<string>(Stopwords()),
            ["synonyms"] = new Dictionary<string, object>
            {
                ["tv"] = new List<string> { "televizyon" },
                ["telefon"] = new List<string> { "cep", "gsm" },
            },
            ["typoTolerance"] = new Dictionary<string, object>
            {
                ["enabled"] = true,
                ["minWordSizeForTypos"] = new Dictionary<string, object> { ["oneTypo"] = 5, ["twoTypos"] = 9 },
                ["disableOnWords"] = new List<string> { "türkiye", "istanbul" },
            },
            ["separatorToIndex"] = new List<string> { "'", "-" },
            ["prefixSearch"] = "last",
        };

        // ---------------------------------------------------------------- tokenize, stem, deasciify (spec 07-09)

        /// <summary>Word, number and punctuation tokens with code point offsets (spec 07).</summary>
        public static IReadOnlyList<Token> Tokenize(string s)
        {
            int[] cps = Uni.CodePoints(Uni.Check(s, "tokenize"));
            var out_ = new List<Token>();
            int n = cps.Length, i = 0;
            while (i < n)
            {
                int c = cps[i];
                if (Uni.IsSpace(c) || Uni.IsFormat(c))
                {
                    i++;
                    continue;
                }
                if (!InRun(c))
                {
                    out_.Add(new Token(Uni.FromCodePoints(cps, i, 1), i, i + 1, "punct"));
                    i++;
                    continue;
                }
                int j = i + 1;
                while (j < n)
                {
                    c = cps[j];
                    bool hasNext = j + 1 < n;
                    bool numberSep = (c == '.' || c == ',') && Uni.IsNd(cps[j - 1]) && hasNext && Uni.IsNd(cps[j + 1]);
                    bool joiner = Uni.In(Apostrophes, c) && IsLmn(cps[j - 1]) && hasNext && IsLmn(cps[j + 1]);
                    if (!(InRun(c) || numberSep || joiner)) break;
                    j++;
                }
                while (Uni.IsFormat(cps[j - 1])) j--;
                int headEnd = j;
                for (int k = i; k < j; k++)
                {
                    if (Uni.In(Apostrophes, cps[k]))
                    {
                        headEnd = k;
                        break;
                    }
                }
                string kind = "number";
                for (int k = i; k < headEnd; k++)
                {
                    if (Uni.IsLetter(cps[k]))
                    {
                        kind = "word";
                        break;
                    }
                }
                out_.Add(new Token(Uni.FromCodePoints(cps, i, j - i), i, j, kind));
                i = j;
            }
            return out_;
        }

        private static bool IsLmn(int c) => Uni.IsLetter(c) || Uni.IsMark(c) || Uni.IsNumeric(c);

        private static bool InRun(int c) => IsLmn(c) || Uni.IsFormat(c);

        /// <summary>Snowball Turkish stem (3.2.0) of one word after Turkish lowercasing (spec 08).</summary>
        public static string Stem(string word)
        {
            if (Uni.Check(word, "stem").Length == 0) return "";
            string low = Lower(word);
            // The Snowball C# runtime counts UTF-16 units and libstemmer counts code points, so each
            // astral character stands in as an unused private-use BMP character while stemming.
            // shortcut: more than 6400 distinct astral characters in one word would run out of placeholders.
            Dictionary<int, char>? placeholder = null;
            Dictionary<char, int>? back = null;
            var sb = new StringBuilder(low.Length);
            char free = '';
            foreach (int c in Uni.CodePoints(low))
            {
                if (c < 0x10000)
                {
                    sb.Append((char)c);
                    continue;
                }
                placeholder ??= new Dictionary<int, char>();
                back ??= new Dictionary<char, int>();
                if (!placeholder.TryGetValue(c, out char p))
                {
                    while (low.IndexOf(free) >= 0) free++;
                    p = free++;
                    placeholder[c] = p;
                    back[p] = c;
                }
                sb.Append(p);
            }
            string stemmed = new Snowball.TurkishStemmer().Stem(sb.ToString());
            if (back == null) return stemmed;
            var restored = new StringBuilder(stemmed.Length);
            foreach (char ch in stemmed)
            {
                if (back.TryGetValue(ch, out int cp)) restored.AppendCp(cp);
                else restored.Append(ch);
            }
            return restored.ToString();
        }

        /// <summary>Restores Turkish letters in ASCII-typed text (spec 09): <c>"Turkce" → "Türkçe"</c>.</summary>
        public static string Deasciify(string s) => TrKit.Deasciify.Run(Uni.Check(s, "deasciify"));

        // ---------------------------------------------------------------- data (spec 05)

        /// <summary>Exception table: <c>words</c>, <c>softening_exempt</c>, <c>double_final</c>, ... (read-only).</summary>
        public static IReadOnlyDictionary<string, object?> Exceptions() => DataStore.Exceptions();

        /// <summary>Turkish letter names, e.g. <c>Ç → çe</c> (read-only).</summary>
        public static IReadOnlyDictionary<string, string> Letters() => DataStore.Letters;

        /// <summary>Known abbreviation readings, e.g. <c>TBMM → tebe emme emme</c> (read-only).</summary>
        public static IReadOnlyDictionary<string, object?> Abbreviations() => DataStore.Abbreviations();

        /// <summary>Search stopwords, stored already folded to ASCII (read-only).</summary>
        public static IReadOnlyList<string> Stopwords() => DataStore.Stopwords;

        /// <summary>A mutable deep copy of the exception table with the caller's sections merged in.</summary>
        public static Dictionary<string, object?> LoadExceptions(IReadOnlyDictionary<string, object?>? overrides = null)
        {
            var merged = (Dictionary<string, object?>)DataStore.Thaw(Exceptions())!;
            if (overrides == null) return merged;
            foreach (var (section, values) in overrides)
            {
                if (values is IReadOnlyDictionary<string, object?> add && merged.TryGetValue(section, out object? cur) && cur is Dictionary<string, object?> current)
                {
                    foreach (var (k, v) in add) current[k] = DataStore.Thaw(v);
                }
                else
                {
                    merged[section] = DataStore.Thaw(values);
                }
            }
            return merged;
        }

        /// <summary>Parsed embedded <c>MANIFEST.json</c> (read-only).</summary>
        public static IReadOnlyDictionary<string, object?> DataManifest() => DataStore.Manifest();
    }
}
