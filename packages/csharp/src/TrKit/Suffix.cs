using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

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
        private static readonly Regex NumberPrefix = new(@"\A[+-]?[0-9]+(?:[.,][0-9]+)*", RegexOptions.CultureInvariant);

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

            var number = NumberPrefix.Match(base_);
            if (number.Success)
            {
                return number.Length < word.Length ? original : NumberPath(number.Value, kind, apostrophe, table);
            }

            var reading = Reading(original);
            if (reading != null) return AcronymPath(original, reading.Value.Reading, kind, apostrophe, table, reading.Value.Override);

            kind = TableKind(kind, base_);
            if (!InnerCaps(original) && WordEntry(table, base_) is IReadOnlyDictionary<string, object?> entry
                && entry.TryGetValue(kind.Canonical(), out object? form))
            {
                return RestoreCase(Convert.ToString(form, System.Globalization.CultureInfo.InvariantCulture) ?? "", original);
            }
            return RestoreCase(Rule(base_, original, kind, apostrophe, table), original);
        }

        /// <summary>Poss equals Acc after a consonant, so the exception table keeps one form.</summary>
        private static SuffixKind TableKind(SuffixKind kind, string base_) =>
            kind == SuffixKind.Poss && Vowels.IndexOf(base_[^1]) < 0 ? SuffixKind.Acc : kind;

        private static object? WordEntry(IReadOnlyDictionary<string, object?> table, string base_) =>
            DataStore.Section(table, "words").TryGetValue(base_, out object? entry) ? entry : null;

        /// <summary>An uppercase letter after the first one: <c>McDonald</c>, <c>İSTANBUL</c>.</summary>
        private static bool InnerCaps(string original)
        {
            string s = Uni.Normalize(original, NormalizationForm.FormC);
            if (s.Length == 0) return false;
            string tail = s.Substring(Uni.First(s) >= 0x10000 ? 2 : 1);
            return !string.Equals(Text.Lower(tail), tail, StringComparison.Ordinal);
        }

        private static string Rule(string base_, string original, SuffixKind kind, bool apostrophe, IReadOnlyDictionary<string, object?> table,
                                   bool reading = false)
        {
            int vowel = LastVowel(base_);
            if (vowel < 0 || kind == SuffixKind.Nom) return base_;
            bool front = FrontVowels.IndexOf((char)vowel) >= 0;
            string a = front ? "e" : "a";
            int lastCp = Uni.LastCp(base_);
            bool endsVowel = lastCp < 0x10000 && Vowels.IndexOf((char)lastCp) >= 0;
            bool proper = StartsUpper(original);
            bool innerCaps = InnerCaps(original);
            string mark = apostrophe && proper ? "'" : "";

            switch (kind)
            {
                case SuffixKind.Dim:
                {
                    // spec 03 P2: poss comes from the exception table when the word has one
                    SuffixKind possKind = TableKind(SuffixKind.Poss, base_);
                    string poss = !reading && !innerCaps && WordEntry(table, base_) is IReadOnlyDictionary<string, object?> entry
                        && entry.TryGetValue(possKind.Canonical(), out object? v)
                        ? Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture) ?? ""
                        : Rule(base_, original, possKind, apostrophe, table, reading);
                    return Rule(poss, original, SuffixKind.Plur, apostrophe, table, reading);
                }
                case SuffixKind.Plur:
                    if (!innerCaps && DataStore.Section(table, "double_final").TryGetValue(base_, out object? doubled)
                        && doubled is string d && d.Length > 0)
                    {
                        return d;
                    }
                    // Türk -> Türkler, but TÜİK -> TÜİK'ler
                    if (!innerCaps || base_.Contains('\'')) mark = "";
                    return base_ + mark + "l" + a + "r";
                case SuffixKind.Eq:
                case SuffixKind.Ins:
                    return base_ + mark + (endsVowel ? "y" : "") + "l" + a;
                case SuffixKind.Abl:
                case SuffixKind.Loc:
                {
                    string dt = lastCp < 0x10000 && HardConsonants.IndexOf((char)lastCp) >= 0 ? "t" : "d";
                    return base_ + mark + dt + a + (kind == SuffixKind.Abl ? "n" : "");
                }
            }

            // gen / dat / acc / poss: the buffer only appears after a vowel-final root.
            string buffer = !endsVowel ? "" : kind == SuffixKind.Gen ? "n" : kind == SuffixKind.Poss ? "s" : "y";
            bool exempt = proper || reading || (DataStore.Section(table, "softening_exempt").TryGetValue(base_, out object? kinds)
                && kinds is IReadOnlyList<object?> list && list.Contains(kind.Canonical()));
            string stem = !endsVowel && !exempt ? Soften(base_) : base_;
            char i = IByVowel[Vowels.IndexOf((char)vowel)];

            if (kind == SuffixKind.Gen) return stem + mark + buffer + i + "n";
            if (kind == SuffixKind.Dat) return stem + mark + buffer + a;
            return stem + mark + buffer + i;
        }

        private static string NumberPath(string text, SuffixKind kind, bool apostrophe, IReadOnlyDictionary<string, object?> table)
        {
            string reading = Text.Numwords(text);
            string last = reading.Substring(reading.LastIndexOf(' ') + 1);
            string added = Rule(last, last, kind, apostrophe, table, true).Substring(last.Length);
            return text + (apostrophe && added.Length > 0 ? "'" : "") + added;
        }

        /// <summary>The reading whose last word decides the harmony, plus an optional explicit suffix.</summary>
        private static (string Reading, string? Override)? Reading(string word)
        {
            var letters = new StringBuilder(word.Length);
            foreach (int c in Uni.CodePoints(Uni.Normalize(word, NormalizationForm.FormC)))
            {
                if (Uni.IsLetter(c)) letters.AppendCp(c);
            }
            string bare = letters.ToString();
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
                added = Rule(last, last, kind, apostrophe, table, true).Substring(last.Length);
            }
            return original + (apostrophe && added.Length > 0 ? "'" : "") + added;
        }

        private static string RestoreCase(string form, string original)
        {
            if (InnerCaps(original))
            {
                int[] source = Uni.CodePoints(Uni.Normalize(original, NormalizationForm.FormC));
                int[] lower = Uni.CodePoints(Text.Lower(original));
                if (source.Length == lower.Length)
                {
                    int[] cps = Uni.CodePoints(form);
                    int kept = 0;
                    while (kept < Math.Min(cps.Length, lower.Length) && cps[kept] == lower[kept]) kept++;
                    return Uni.FromCodePoints(source, 0, kept) + Uni.FromCodePoints(cps, kept, cps.Length - kept);
                }
            }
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
            if (p < 0 || word.Count(c => Vowels.IndexOf(c) >= 0) < 2) return word;
            return word.Substring(0, word.Length - 1) + (word.EndsWith("nk", StringComparison.Ordinal) ? 'g' : "bcğ"[p]);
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
