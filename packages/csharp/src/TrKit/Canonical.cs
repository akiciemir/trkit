using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace TrKit
{
    /// <summary>
    /// NFC and NFD from data/unicode/nfc.json, for runtimes without ICU: with InvariantGlobalization (the default of the
    /// Alpine container images) string.Normalize returns non-ASCII text unchanged instead of failing.
    /// </summary>
    internal static class Canonical
    {
        internal static readonly bool PlatformNormalizes = "e\u0301".Normalize(NormalizationForm.FormC) == "\u00e9";

        private const int SBase = 0xAC00, LBase = 0x1100, VBase = 0x1161, TBase = 0x11A7;
        private const int LCount = 19, VCount = 21, TCount = 28, NCount = VCount * TCount, SCount = LCount * NCount;

        private static readonly Lazy<(Dictionary<int, int[]> Decompose, Dictionary<(int, int), int> Compose, Dictionary<int, int> Ccc)> Tables = new(Load);

        internal static string Normalize(string s, NormalizationForm form)
        {
            if (form is NormalizationForm.FormKC or NormalizationForm.FormKD)
            {
                throw new PlatformNotSupportedException("NFKC and NFKD need ICU; this runtime uses InvariantGlobalization");
            }
            if (s.All(char.IsAscii)) return s;
            List<int> cps = Decompose(s);
            if (form == NormalizationForm.FormC) cps = Compose(cps);
            var sb = new StringBuilder(cps.Count);
            foreach (int c in cps) sb.AppendCp(c);
            return sb.ToString();
        }

        private static int Ccc(int c) => Tables.Value.Ccc.GetValueOrDefault(c);

        private static List<int> Decompose(string s)
        {
            var out_ = new List<int>(s.Length);
            foreach (int c in Uni.CodePoints(s)) Decompose(c, out_);
            // canonical ordering: stable sort of every run of non-starters
            for (int i = 0; i < out_.Count; i++)
            {
                int start = i;
                while (i < out_.Count && Ccc(out_[i]) != 0) i++;
                if (i - start < 2) continue;
                int[] run = out_.Skip(start).Take(i - start).OrderBy(Ccc).ToArray();
                for (int k = 0; k < run.Length; k++) out_[start + k] = run[k];
            }
            return out_;
        }

        private static void Decompose(int c, List<int> out_)
        {
            if (c is >= SBase and < SBase + SCount)
            {
                int i = c - SBase;
                out_.Add(LBase + i / NCount);
                out_.Add(VBase + i % NCount / TCount);
                if (i % TCount != 0) out_.Add(TBase + i % TCount);
            }
            else if (Tables.Value.Decompose.TryGetValue(c, out int[]? parts))
            {
                foreach (int part in parts) Decompose(part, out_);
            }
            else
            {
                out_.Add(c);
            }
        }

        private static List<int> Compose(List<int> cps)
        {
            var out_ = new List<int>(cps.Count);
            int starter = -1, lastCcc = 0;
            foreach (int c in cps)
            {
                int ccc = Ccc(c);
                if (starter >= 0 && (lastCcc == 0 || lastCcc < ccc) && Pair(out_[starter], c) is int composed)
                {
                    out_[starter] = composed;
                    continue;
                }
                if (ccc == 0) starter = out_.Count;
                lastCcc = ccc;
                out_.Add(c);
            }
            return out_;
        }

        private static int? Pair(int a, int b)
        {
            if (a is >= LBase and < LBase + LCount && b is >= VBase and < VBase + VCount)
            {
                return SBase + ((a - LBase) * VCount + (b - VBase)) * TCount;
            }
            if (a is >= SBase and < SBase + SCount && (a - SBase) % TCount == 0 && b is > TBase and < TBase + TCount)
            {
                return a + b - TBase;
            }
            return Tables.Value.Compose.TryGetValue((a, b), out int c) ? c : null;
        }

        private static (Dictionary<int, int[]>, Dictionary<(int, int), int>, Dictionary<int, int>) Load()
        {
            var doc = DataStore.UnicodeTables();
            static int Num(string s) => int.Parse(s, CultureInfo.InvariantCulture);
            return (
                DataStore.Section(doc, "decompose").ToDictionary(e => Num(e.Key), e => ((IReadOnlyList<object?>)e.Value!).Select(v => (int)(long)v!).ToArray()),
                DataStore.Section(doc, "compose").ToDictionary(e => (Num(e.Key.Split(',')[0]), Num(e.Key.Split(',')[1])), e => (int)(long)e.Value!),
                DataStore.Section(doc, "ccc").ToDictionary(e => Num(e.Key), e => (int)(long)e.Value!));
        }
    }
}
