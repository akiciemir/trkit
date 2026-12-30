using System;
using System.Collections.Generic;
using System.Linq;

namespace TrKit
{
    /// <summary>Noun suffix kinds (spec 03 section 2).</summary>
    public enum SuffixKind
    {
        Nom,
        Gen,
        Dat,
        Abl,
        Loc,
        Eq,
        Ins,
        Acc,
        Plur,
        Dim,
        /// <summary>Third person singular possessive: arabası, evi.</summary>
        Poss,
    }

    /// <summary>Canonical names and accepted aliases of <see cref="SuffixKind"/>.</summary>
    public static class SuffixKinds
    {
        private static readonly Dictionary<SuffixKind, string[]> AliasTable = new()
        {
            [SuffixKind.Nom] = new[] { "nominal", "isim" },
            [SuffixKind.Gen] = new[] { "genitive", "ilgi", "genel" },
            [SuffixKind.Dat] = new[] { "dative", "yönelme", "hedef" },
            [SuffixKind.Abl] = new[] { "ablative", "ayrilma", "çıkma" },
            [SuffixKind.Loc] = new[] { "locative", "bulunma" },
            [SuffixKind.Eq] = new[] { "equative", "esitlik" },
            [SuffixKind.Ins] = new[] { "instrumental", "arac" },
            [SuffixKind.Acc] = new[] { "accusative", "belirtme" },
            [SuffixKind.Poss] = new[] { "possessive", "iyelik" },
            [SuffixKind.Plur] = new[] { "plural", "cogul", "çoğul" },
            [SuffixKind.Dim] = Array.Empty<string>(),
        };

        private static readonly Dictionary<string, SuffixKind> Lookup = Build();

        private static Dictionary<string, SuffixKind> Build()
        {
            var lookup = new Dictionary<string, SuffixKind>(StringComparer.Ordinal);
            foreach (var (kind, aliases) in AliasTable)
            {
                lookup[kind.Canonical()] = kind;
                foreach (string a in aliases) lookup[a] = kind;
            }
            return lookup;
        }

        /// <summary>Lowercase name used by the spec and the vectors, e.g. "acc".</summary>
        public static string Canonical(this SuffixKind kind) => kind switch
        {
            SuffixKind.Nom => "nom",
            SuffixKind.Gen => "gen",
            SuffixKind.Dat => "dat",
            SuffixKind.Abl => "abl",
            SuffixKind.Loc => "loc",
            SuffixKind.Eq => "eq",
            SuffixKind.Ins => "ins",
            SuffixKind.Acc => "acc",
            SuffixKind.Plur => "plur",
            SuffixKind.Dim => "dim",
            SuffixKind.Poss => "poss",
            _ => throw new ArgumentOutOfRangeException(nameof(kind), kind, "unknown suffix kind"),
        };

        public static IReadOnlyList<string> Aliases(this SuffixKind kind) =>
            AliasTable.TryGetValue(kind, out string[]? a) ? a : throw new ArgumentOutOfRangeException(nameof(kind), kind, "unknown suffix kind");

        /// <summary>Canonical name or alias to kind; an unknown name throws, it is never guessed.</summary>
        public static SuffixKind Parse(string kind)
        {
            if (kind == null) throw new ArgumentNullException(nameof(kind), "suffix kind must be a string, got null");
            if (Lookup.TryGetValue(kind, out SuffixKind k)) return k;
            string expected = string.Join(", ", AliasTable.Keys.Select(x => x.Canonical()).OrderBy(x => x, StringComparer.Ordinal));
            throw new ArgumentException("unknown suffix kind '" + kind + "'; expected one of " + expected, nameof(kind));
        }
    }
}
