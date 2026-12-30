using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace TrKit
{
    /// <summary>Code point helpers; a lone surrogate counts as one code point, as in Java and Python.</summary>
    internal static class Uni
    {
        internal static int[] CodePoints(string s)
        {
            var cps = new List<int>(s.Length);
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (char.IsHighSurrogate(c) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1]))
                {
                    cps.Add(char.ConvertToUtf32(c, s[i + 1]));
                    i++;
                }
                else
                {
                    cps.Add(c);
                }
            }
            return cps.ToArray();
        }

        internal static StringBuilder AppendCp(this StringBuilder sb, int c)
        {
            if (c < 0x10000) return sb.Append((char)c);
            c -= 0x10000;
            return sb.Append((char)(0xD800 + (c >> 10))).Append((char)(0xDC00 + (c & 0x3FF)));
        }

        internal static string FromCodePoints(int[] cps, int start, int count)
        {
            var sb = new StringBuilder(count);
            for (int i = start; i < start + count; i++) sb.AppendCp(cps[i]);
            return sb.ToString();
        }

        internal static string Str(int c) => new StringBuilder(2).AppendCp(c).ToString();

        internal static bool In(string set, int c) =>
            c < 0x10000 ? set.IndexOf((char)c) >= 0 : set.Contains(Str(c), StringComparison.Ordinal);

        internal static int Length(string s)
        {
            int n = 0;
            for (int i = 0; i < s.Length; i++, n++)
            {
                if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) i++;
            }
            return n;
        }

        /// <summary>UTF-16 index of the code point at position <paramref name="n"/>.</summary>
        internal static int Offset(string s, int n)
        {
            int i = 0;
            for (; n > 0 && i < s.Length; n--, i++)
            {
                if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) i++;
            }
            return i;
        }

        internal static int First(string s) => At(s, 0, s.Length);

        internal static int LastCp(string s) => s.Length == 0 ? -1 : Before(s, 0, s.Length);

        private static int At(string s, int i, int end) =>
            char.IsHighSurrogate(s[i]) && i + 1 < end && char.IsLowSurrogate(s[i + 1]) ? char.ConvertToUtf32(s[i], s[i + 1]) : s[i];

        private static int Before(string s, int start, int end) =>
            char.IsLowSurrogate(s[end - 1]) && end - 2 >= start && char.IsHighSurrogate(s[end - 2])
                ? char.ConvertToUtf32(s[end - 2], s[end - 1])
                : s[end - 1];

        internal static UnicodeCategory Category(int c) =>
            c is >= 0xD800 and <= 0xDFFF ? UnicodeCategory.Surrogate : CharUnicodeInfo.GetUnicodeCategory(c);

        /// <summary>Python's str.isalpha() for one code point.</summary>
        internal static bool IsLetter(int c) => Category(c) switch
        {
            UnicodeCategory.UppercaseLetter or UnicodeCategory.LowercaseLetter or UnicodeCategory.TitlecaseLetter
                or UnicodeCategory.ModifierLetter or UnicodeCategory.OtherLetter => true,
            _ => false,
        };

        internal static bool IsMark(int c) => Category(c) switch
        {
            UnicodeCategory.NonSpacingMark or UnicodeCategory.SpacingCombiningMark or UnicodeCategory.EnclosingMark => true,
            _ => false,
        };

        internal static bool IsFormat(int c) => Category(c) == UnicodeCategory.Format;

        internal static bool IsNd(int c) => Category(c) == UnicodeCategory.DecimalDigitNumber;

        internal static bool IsNumeric(int c) => Category(c) switch
        {
            UnicodeCategory.DecimalDigitNumber or UnicodeCategory.LetterNumber or UnicodeCategory.OtherNumber => true,
            _ => false,
        };

        /// <summary>Python's str.isdigit(): Numeric_Type Digit or Decimal.</summary>
        internal static bool IsDigit(int c) =>
            c is < 0xD800 or > 0xDFFF && CharUnicodeInfo.GetDigitValue(Str(c), 0) >= 0;

        /// <summary>Python's str.isupper() for one code point: Lu plus the Other_Uppercase letters.</summary>
        internal static bool IsUpper(int c) =>
            Category(c) == UnicodeCategory.UppercaseLetter
            || c is >= 0x2160 and <= 0x216F or >= 0x24B6 and <= 0x24CF
                or >= 0x1F130 and <= 0x1F149 or >= 0x1F150 and <= 0x1F169 or >= 0x1F170 and <= 0x1F189;

        internal static bool IsCased(int c) => Category(c) switch
        {
            UnicodeCategory.UppercaseLetter or UnicodeCategory.LowercaseLetter or UnicodeCategory.TitlecaseLetter => true,
            _ => IsUpper(c),
        };

        // shortcut: Case_Ignorable from general categories plus the Word_Break MidLetter/MidNumLet/Single_Quote set.
        internal static bool IsCaseIgnorable(int c) => Category(c) switch
        {
            UnicodeCategory.NonSpacingMark or UnicodeCategory.EnclosingMark or UnicodeCategory.Format
                or UnicodeCategory.ModifierLetter or UnicodeCategory.ModifierSymbol => true,
            _ => In("'.:··՟״‘’․‧︓﹒﹕＇．：", c),
        };

        /// <summary>Python's str.isspace().</summary>
        internal static bool IsSpace(int c) =>
            c is >= 0x09 and <= 0x0d or >= 0x1c and <= 0x20 or 0x85 or 0xa0 or 0x1680 or >= 0x2000 and <= 0x200a
                or 0x2028 or 0x2029 or 0x202f or 0x205f or 0x3000;

        internal static int ToLower(int c) => c is >= 0xD800 and <= 0xDFFF ? c : Rune.ToLowerInvariant(new Rune(c)).Value;

        internal static int ToUpper(int c) => c is >= 0xD800 and <= 0xDFFF ? c : Rune.ToUpperInvariant(new Rune(c)).Value;

        /// <summary>string.Normalize that tolerates lone surrogates and U+FFFE by normalising the text around them.</summary>
        internal static string Normalize(string s, NormalizationForm form)
        {
            if (!Canonical.PlatformNormalizes) return Canonical.Normalize(s, form);
            try
            {
                return s.Normalize(form);
            }
            catch (ArgumentException)
            {
                var sb = new StringBuilder(s.Length);
                int start = 0;
                for (int i = 0; i < s.Length; i++)
                {
                    char c = s[i];
                    if (char.IsHighSurrogate(c) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1]))
                    {
                        i++;
                        continue;
                    }
                    if (!char.IsSurrogate(c) && c != '\uFFFE') continue;
                    sb.Append(s.AsSpan(start, i - start).ToString().Normalize(form)).Append(c);
                    start = i + 1;
                }
                return sb.Append(s.Substring(start).Normalize(form)).ToString();
            }
        }

        internal static string Strip(string s, Func<int, bool> p)
        {
            int start = 0, end = s.Length;
            while (start < end)
            {
                int c = At(s, start, end);
                if (!p(c)) break;
                start += c >= 0x10000 ? 2 : 1;
            }
            while (end > start)
            {
                int c = Before(s, start, end);
                if (!p(c)) break;
                end -= c >= 0x10000 ? 2 : 1;
            }
            return s.Substring(start, end - start);
        }

        /// <summary>Python's str.split() with no argument.</summary>
        internal static List<string> Split(string s)
        {
            var out_ = new List<string>();
            var cur = new StringBuilder();
            foreach (int c in CodePoints(s))
            {
                if (IsSpace(c))
                {
                    if (cur.Length > 0) out_.Add(cur.ToString());
                    cur.Clear();
                }
                else
                {
                    cur.AppendCp(c);
                }
            }
            if (cur.Length > 0) out_.Add(cur.ToString());
            return out_;
        }

        internal static string Check(string? s, string fn) =>
            s ?? throw new ArgumentNullException(nameof(s), fn + "() expects a string, got null");
    }
}
