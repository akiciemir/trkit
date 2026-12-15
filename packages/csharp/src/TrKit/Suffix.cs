using System;
using System.Collections.Generic;
using System.Linq;

namespace TrKit
{
    /// <summary>Turkish noun suffix engine (spec 03); the exception table wins over the rules.</summary>
    internal static class Suffix
    {
        private const string Vowels = "aeıioöuüâîû";
        // The I of -(n)In and -I follows the last vowel with a/e lowered to ı/i; same order as Vowels.
        private const string IByVowel = "ıiıiuüuüıiu";
        private const string FrontVowels = "eiöüî";
        private const string HardConsonants = "fstkçşhp";

        internal static string Apply(string word, SuffixKind kind, bool apostrophe)
        {
            if (!Enum.IsDefined(kind)) throw new ArgumentOutOfRangeException(nameof(kind), kind, "unknown suffix kind");
            word = Uni.Strip(Uni.Check(word, "suffix"), Uni.IsSpace);
            if (word.Length == 0) return "";

            var table = DataStore.Exceptions();

            if (DataStore.Section(table, "repair").TryGetValue(word, out object? repaired) && repaired is string r) word = r;
            if (word.Length == 0) return "";

            string original = word;
            string base_ = Text.Lower(word);
            if (base_.Length == 0) return "";

            int numberEnd = MatchNumber(base_);
            if (numberEnd > 0)
            {
                string tail = word.Substring(Math.Min(numberEnd, word.Length));
                return NumberPath(original, base_.Substring(0, numberEnd), tail, kind, apostrophe, table);
            }

            var reading = Reading(original);
            if (reading != null) return AcronymPath(original, reading.Value.Reading, kind, apostrophe, table, reading.Value.Override);

            if (WordEntry(table, base_) is IReadOnlyDictionary<string, object?> entry && entry.TryGetValue(kind.Canonical(), out object? form))
            {
                return RestoreCase(Convert.ToString(form, System.Globalization.CultureInfo.InvariantCulture) ?? "", original);
            }
            return RestoreCase(Rule(base_, original, kind, apostrophe, table), original);
        }

        private static object? WordEntry(IReadOnlyDictionary<string, object?> table, string base_)
        {
            var words = DataStore.Section(table, "words");
            if (words.TryGetValue(base_, out object? entry) && entry != null) return entry;
            return words.TryGetValue(Text.Fold(base_), out entry) ? entry : null;
        }

        /// <summary>Length of the <c>[+-]?\d+([.,]\d+)*</c> prefix in UTF-16 units, 0 when there is none.</summary>
        private static int MatchNumber(string s)
        {
            int i = 0;
            if (i < s.Length && (s[i] == '+' || s[i] == '-')) i++;
            int digits = Digits(s, i);
            if (digits == i) return 0;
            i = digits;
            while (i < s.Length && (s[i] == '.' || s[i] == ','))
            {
                int next = Digits(s, i + 1);
                if (next == i + 1) break;
                i = next;
            }
            return i;
        }

        private static int Digits(string s, int i)
        {
            while (i < s.Length)
            {
                int c = Uni.First(s.Substring(i, Math.Min(2, s.Length - i)));
                if (!Uni.IsNd(c)) break;
                i += c >= 0x10000 ? 2 : 1;
            }
            return i;
        }

        private static string Rule(string base_, string original, SuffixKind kind, bool apostrophe, IReadOnlyDictionary<string, object?> table)
        {
            int vowel = LastVowel(base_);
            if (vowel < 0) return base_;
            bool front = FrontVowels.IndexOf((char)vowel) >= 0;
            string a = front ? "e" : "a";
            int lastCp = Uni.LastCp(base_);
            bool endsVowel = lastCp < 0x10000 && Vowels.IndexOf((char)lastCp) >= 0;
            bool absorb = front && (vowel == 'ö' || vowel == 'ü');
            string mark = apostrophe && StartsUpper(original) ? "'" : "";

            switch (kind)
            {
                case SuffixKind.Dim:
                {
                    // spec 03 P2: acc comes from the exception table when the word has one
                    string acc = WordEntry(table, base_) is IReadOnlyDictionary<string, object?> entry && entry.TryGetValue("acc", out object? v)
                        ? Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture) ?? ""
                        : Rule(base_, original, SuffixKind.Acc, apostrophe, table);
                    return Rule(Text.Lower(acc), acc, SuffixKind.Plur, apostrophe, table);
                }
                case SuffixKind.Nom:
                    return base_;
                case SuffixKind.Plur:
                    if (DataStore.Section(table, "double_final").TryGetValue(base_, out object? doubled) && doubled is string d && d.Length > 0)
                    {
                        return RestoreCase(d, original);
                    }
                    return base_ + mark + "l" + a + "r";
                case SuffixKind.Eq:
                case SuffixKind.Ins:
                    return base_ + mark + "l" + a;
                case SuffixKind.Abl:
                case SuffixKind.Loc:
                {
                    string dt = lastCp < 0x10000 && HardConsonants.IndexOf((char)lastCp) >= 0 ? "t" : "d";
                    return base_ + mark + dt + a + (kind == SuffixKind.Abl ? "n" : "");
                }
            }

            // gen / dat / acc: the buffer only appears after a vowel-final root.
            string buffer = absorb || !endsVowel ? "" : kind == SuffixKind.Gen ? "n" : kind == SuffixKind.Dat ? "y" : "s";
            bool exempt = DataStore.Section(table, "softening_exempt").TryGetValue(base_, out object? kinds)
                && kinds is IReadOnlyList<object?> list && list.Contains(kind.Canonical());
            string stem = !endsVowel && !exempt ? Soften(base_) : base_;
            char i = IByVowel[Vowels.IndexOf((char)vowel)];

            if (kind == SuffixKind.Gen) return stem + mark + buffer + i + "n";
            if (kind == SuffixKind.Dat) return stem + mark + buffer + a;
            return stem + mark + buffer + i;
        }

        private static string NumberPath(string original, string core, string tail, SuffixKind kind, bool apostrophe,
                                         IReadOnlyDictionary<string, object?> table)
        {
            if (tail.Length != 0) return original;
            string text = core.Replace('.', ',');
            int comma = text.IndexOf(',');
            string reading = Text.Numwords(Text.ParseDigits(comma >= 0 ? text.Substring(0, comma) : text, original));
            string last = reading.Substring(reading.LastIndexOf(' ') + 1);
            string piece = Rule(last, last, kind, apostrophe, table);
            string added = piece.StartsWith(last, StringComparison.Ordinal) ? piece.Substring(last.Length) : piece;
            string sign = "";
            string body = text;
            if (body.StartsWith('+') || body.StartsWith('-'))
            {
                sign = body.Substring(0, 1);
                body = body.Substring(1);
            }
            return sign + body + (apostrophe ? "'" : "") + added;
        }

        /// <summary>The reading whose last word decides the harmony, plus an optional explicit suffix.</summary>
        private static (string Reading, string? Override)? Reading(string word)
        {
            string bare = new string(word.Where(c => c is >= 'A' and <= 'Z' or >= 'a' and <= 'z').ToArray());
            var abbr = DataStore.Abbreviations();
            abbr.TryGetValue(bare, out object? known);
            if (!Truthy(known)) abbr.TryGetValue(word, out known);
            string? over = null;
            if (known is IReadOnlyDictionary<string, object?> m)
            {
                m.TryGetValue("suffix", out object? o);
                over = Truthy(o) ? Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture) : null;
                m.TryGetValue("reading", out known);
            }
            if (Truthy(known)) return (Convert.ToString(known, System.Globalization.CultureInfo.InvariantCulture)!, over);
            if (bare.Length >= 2 && bare.All(c => c is >= 'A' and <= 'Z')
                && DataStore.Letters.TryGetValue(bare.Substring(bare.Length - 1), out string? lastName) && lastName.Length > 0)
            {
                return (lastName, null);
            }
            return null;
        }

        private static string AcronymPath(string original, string reading, SuffixKind kind, bool apostrophe,
                                          IReadOnlyDictionary<string, object?> table, string? over)
        {
            string added;
            if (over != null)
            {
                added = over;
            }
            else
            {
                string last = reading.Substring(reading.LastIndexOf(' ') + 1);
                if (last.Length == 0) return original;
                string piece = Rule(last, last, kind, apostrophe, table);
                added = piece.StartsWith(last, StringComparison.Ordinal) ? piece.Substring(last.Length) : piece;
            }
            return original + (apostrophe ? "'" : "") + added;
        }

        private static string RestoreCase(string form, string original)
        {
            if (StartsUpper(original) && form.Length > 0)
            {
                int n = Uni.First(form) >= 0x10000 ? 2 : 1;
                return Text.Upper(form.Substring(0, n)) + form.Substring(n);
            }
            return form;
        }

        private static bool StartsUpper(string s) => s.Length > 0 && Uni.IsUpper(Uni.First(s));

        private static int LastVowel(string word)
        {
            for (int i = word.Length - 1; i >= 0; i--)
            {
                if (Vowels.IndexOf(word[i]) >= 0) return word[i];
            }
            return -1;
        }

        private static string Soften(string word)
        {
            int last = Uni.LastCp(word);
            int p = last < 0x10000 ? "pçk".IndexOf((char)last) : -1;
            return p < 0 ? word : word.Substring(0, word.Length - 1) + "bcğ"[p];
        }

        private static bool Truthy(object? o) => o switch
        {
            null => false,
            string s => s.Length > 0,
            IReadOnlyDictionary<string, object?> m => m.Count > 0,
            _ => true,
        };
    }
}
