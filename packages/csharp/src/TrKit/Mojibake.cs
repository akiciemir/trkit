using System.Linq;
using System.Text;

namespace TrKit
{
    public static partial class Text
    {
        // spec 02 section 5; 'ç' is deliberately absent, it is a core Turkish letter.
        private const string MojiScoreChars = "ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö";

        private static readonly Encoding StrictUtf8 = new UTF8Encoding(false, true);

        // latin-1, cp1252, cp1254, iso-8859-9 with the code points each one leaves undefined, as in Python and Java
        // (.NET maps those cp125x holes to C1 controls, which would let a segment round-trip that should not).
        private static readonly (Encoding Encoding, string Holes)[] MojiEncodings =
        {
            (Strict(28591), ""),
            (Strict(1252), "\u0081\u008d\u008f\u0090\u009d"),
            (Strict(1254), "\u0081\u008d\u008e\u008f\u0090\u009d\u009e"),
            (Strict(28599), ""),
        };

        private static Encoding Strict(int codePage) =>
            CodePagesEncodingProvider.Instance.GetEncoding(codePage, EncoderFallback.ExceptionFallback, DecoderFallback.ExceptionFallback)
            ?? Encoding.GetEncoding(codePage, EncoderFallback.ExceptionFallback, DecoderFallback.ExceptionFallback);

        /// <summary>Undo UTF-8 text decoded as latin-1/cp1252/cp1254/iso-8859-9; a change is kept only when the score drops.</summary>
        public static string FixMojibake(string s)
        {
            if (Uni.Check(s, "fixMojibake").Length == 0) return "";
            for (int pass = 0; pass < 2; pass++)
            {
                string candidate = RepairPass(s);
                if (candidate == s) break;
                s = candidate;
            }
            return s;
        }

        private static int MojiScore(string s) =>
            Uni.CodePoints(s).Count(c => Uni.In(MojiScoreChars, c) || c is >= 0x80 and <= 0x9f);

        private static byte[]? Encode(string s, (Encoding Encoding, string Holes) cs)
        {
            if (cs.Holes.Length > 0 && s.IndexOfAny(cs.Holes.ToCharArray()) >= 0) return null;
            try
            {
                return cs.Encoding.GetBytes(s);
            }
            catch (EncoderFallbackException)
            {
                return null;
            }
        }

        private static bool Decodable(int c)
        {
            if (c < 0x80) return true;
            if (c >= 0x10000 || c is >= 0xD800 and <= 0xDFFF) return false;
            string one = Uni.Str(c);
            return MojiEncodings.Any(cs => Encode(one, cs) != null);
        }

        private static string RepairSegment(string segment)
        {
            string best = segment;
            int bestScore = MojiScore(segment);
            foreach (var cs in MojiEncodings)
            {
                byte[]? raw = Encode(segment, cs);
                if (raw == null) continue;
                string candidate;
                try
                {
                    candidate = StrictUtf8.GetString(raw);
                }
                catch (DecoderFallbackException)
                {
                    continue;
                }
                int score = MojiScore(candidate);
                if (score < bestScore)
                {
                    best = candidate;
                    bestScore = score;
                }
            }
            return best;
        }

        private static string RepairPass(string s)
        {
            var result = new StringBuilder(s.Length);
            var segment = new StringBuilder();
            foreach (int c in Uni.CodePoints(s))
            {
                if (Decodable(c))
                {
                    segment.AppendCp(c);
                    continue;
                }
                if (segment.Length > 0)
                {
                    result.Append(RepairSegment(segment.ToString()));
                    segment.Clear();
                }
                result.AppendCp(c);
            }
            if (segment.Length > 0) result.Append(RepairSegment(segment.ToString()));
            return result.ToString();
        }
    }
}
