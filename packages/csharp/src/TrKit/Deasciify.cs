using System;
using System.Collections.Generic;

namespace TrKit
{
    /// <summary>Deniz Yüret's decision-list deasciifier (spec 09).</summary>
    internal static class Deasciify
    {
        private const string Candidates = "cCgGiIoOsSuU";
        private const string Turkish = "çÇğĞıİöÖşŞüÜ";
        private const string Right = "ccggiioossuu";
        private const string Left = "CCGGIiOOSSUU";

        private static readonly Lazy<(int Size, Dictionary<char, Dictionary<string, long>> Patterns)> Table = new(Load);

        private static (int, Dictionary<char, Dictionary<string, long>>) Load()
        {
            var doc = DataStore.Deasciify();
            int size = (int)(long)doc["context_size"]!;
            var patterns = new Dictionary<char, Dictionary<string, long>>();
            foreach (var (key, value) in DataStore.Section(doc, "patterns"))
            {
                var map = new Dictionary<string, long>(StringComparer.Ordinal);
                foreach (var (pattern, rank) in (IReadOnlyDictionary<string, object?>)value!) map[pattern] = (long)rank!;
                patterns[key[0]] = map;
            }
            return (size, patterns);
        }

        internal static string Run(string s)
        {
            var (size, patterns) = Table.Value;
            int[] cps = Uni.CodePoints(s);
            for (int i = 0; i < cps.Length; i++)
            {
                int k = cps[i] < 0x80 ? Candidates.IndexOf((char)cps[i]) : -1;
                if (k < 0) continue;
                char key = char.ToLowerInvariant((char)cps[i]);
                bool m = patterns.TryGetValue(key, out var p) && Matches(p, Context(cps, i, size), size);
                if (m != (cps[i] == 'I')) cps[i] = Turkish[k];
            }
            return Uni.FromCodePoints(cps, 0, cps.Length);
        }

        private static char Map(int c, string turkishTo)
        {
            if (c is >= 'a' and <= 'z') return (char)c;
            if (c is >= 'A' and <= 'Z') return (char)(c + 32);
            int t = c < 0x10000 ? Turkish.IndexOf((char)c) : -1;
            return t < 0 ? '\0' : turkishTo[t];
        }

        private static string Context(int[] cps, int point, int size)
        {
            var s = new char[2 * size + 1];
            Array.Fill(s, ' ');
            s[size] = 'X';
            int i = size + 1;
            int index = point + 1;
            bool space = false;
            while (i < s.Length && !space && index < cps.Length)
            {
                char x = Map(cps[index], Right);
                if (x == '\0')
                {
                    i++;
                    space = true;
                }
                else
                {
                    s[i++] = x;
                    space = false;
                }
                index++;
            }
            int length = i;
            i = size - 1;
            index = point - 1;
            space = false;
            while (i >= 0 && index >= 0)
            {
                char x = Map(cps[index], Left);
                if (x == '\0')
                {
                    if (!space)
                    {
                        i--;
                        space = true;
                    }
                }
                else
                {
                    s[i--] = x;
                    space = false;
                }
                index--;
            }
            return new string(s, 0, length);
        }

        private static bool Matches(Dictionary<string, long> patterns, string context, int size)
        {
            long rank = 2L * patterns.Count;
            for (int start = 0; start <= size; start++)
            {
                for (int end = size + 1; end <= context.Length; end++)
                {
                    if (patterns.TryGetValue(context.Substring(start, end - start), out long v) && v != 0 && Math.Abs(v) < Math.Abs(rank))
                    {
                        rank = v;
                    }
                }
            }
            return rank > 0;
        }
    }
}
