namespace TrKit
{
    /// <summary>Options of <see cref="Text.Clean(string, CleanOptions?)"/>; a null or empty <see cref="Form"/> skips Unicode normalisation.</summary>
    public sealed record CleanOptions
    {
        public static CleanOptions Default { get; } = new();

        /// <summary>"NFC" (default), "NFD", "NFKC", "NFKD", or null to skip.</summary>
        public string? Form { get; init; } = "NFC";
        public bool CollapseSpaces { get; init; } = true;
        public bool Trim { get; init; } = true;
        /// <summary>Also drop bidirectional control characters.</summary>
        public bool Directions { get; init; }
        /// <summary>Keep U+200C ZERO WIDTH NON-JOINER.</summary>
        public bool KeepZwnj { get; init; }
    }

    /// <summary>Options of <see cref="Text.Slug(string, SlugOptions?)"/>; a null <see cref="MaxLen"/> means unlimited.</summary>
    public sealed record SlugOptions
    {
        public static SlugOptions Default { get; } = new();

        public string Sep { get; init; } = "-";
        /// <summary>Characters kept as they are instead of turning into <see cref="Sep"/>.</summary>
        public string Keep { get; init; } = "";
        public int? MaxLen { get; init; }
        public int MinLen { get; init; } = 1;
        public CleanOptions Clean { get; init; } = CleanOptions.Default;
    }

    /// <summary>Options of <see cref="Text.Normalize(string, NormalizeOptions?)"/>.</summary>
    public sealed record NormalizeOptions
    {
        public static NormalizeOptions Default { get; } = new();

        public bool Mojibake { get; init; }
        public bool Fold { get; init; }
        public bool StripDiacritics { get; init; }
        public CleanOptions Clean { get; init; } = CleanOptions.Default;
    }

    /// <summary>One token of <see cref="Text.Tokenize"/>; offsets count code points, <see cref="Kind"/> is "word", "number" or "punct".</summary>
    public sealed record Token(string Text, int Start, int End, string Kind);

    /// <summary>One token of <see cref="Text.SearchTokens"/>: what to show, the search key and its 5-letter stem.</summary>
    public sealed record SearchToken(string Display, string Key, string Stem);
}
