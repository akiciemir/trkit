using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using TrKit;

// trkit conformance runner (spec 06 section 3).
// Exit 0: every record matched or was xfail. Exit 1: a real mismatch. Exit 2: unreadable vectors, schema or version error.
internal static class Program
{
    private static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        try
        {
            return Run(args);
        }
        catch (VectorError e)
        {
            Console.Error.WriteLine(e.Message);
            return 2;
        }
    }

    private static int Run(string[] args)
    {
        string? data = null;
        var modules = new HashSet<string>(StringComparer.Ordinal);
        bool json = false, quiet = false;
        for (int i = 0; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--data":
                case "--module":
                    if (i + 1 >= args.Length) throw new VectorError(args[i] + " needs a value");
                    if (args[i] == "--data") data = args[++i];
                    else modules.Add(args[++i]);
                    break;
                case "--json": json = true; break;
                case "--quiet": quiet = true; break;
                default: throw new VectorError("unknown argument: " + args[i]);
            }
        }
        data ??= Directory.Exists("data") ? "data" : Path.Combine("packages", "csharp", "data");
        if (!Directory.Exists(data)) throw new VectorError("data directory not found: " + data);

        string vectors = Path.Combine(data, "vectors");
        var paths = Directory.Exists(vectors)
            ? Directory.GetFiles(vectors, "*.json")
                // suffix.corpus.json is repo-only, not a conformance vector
                .Where(p => Path.GetFileName(p) != "suffix.corpus.json")
                .Where(p => modules.Count == 0 || modules.Contains(Path.GetFileNameWithoutExtension(p)))
                .OrderBy(p => p, StringComparer.Ordinal)
                .ToList()
            : new List<string>();
        if (paths.Count == 0) throw new VectorError("no vector files selected");

        var reports = paths.Select(RunFile).ToList();
        long failed = reports.Sum(r => (long)r["failed"]!);
        long total = reports.Sum(r => (long)r["total"]!);
        long xfail = reports.Sum(r => (long)r["xfail"]!);

        if (json)
        {
            Console.WriteLine(Write(new Dictionary<string, object?>
            {
                ["spec"] = Text.SpecVersion(),
                ["unicode"] = Text.UnicodeVersion(),
                ["total"] = total,
                ["passed"] = total - failed,
                ["failed"] = failed,
                ["xfail"] = xfail,
                ["files"] = reports,
            }));
        }
        else if (!quiet)
        {
            foreach (var r in reports)
            {
                long f = (long)r["failed"]!, x = (long)r["xfail"]!;
                string line = (f == 0 ? "PASS " : "FAIL ") + r["file"] + " " + r["passed"] + "/" + r["total"];
                if (x > 0) line += " (" + x + " xfail)";
                if (f > 0) line += " (" + f + " mismatch)";
                Console.WriteLine(line);
                foreach (var m in ((List<Dictionary<string, object?>>)r["mismatches"]!).Take(20))
                {
                    Console.WriteLine("  #" + m["index"] + "  " + m["fn"] + "  in=" + Write(m["in"]) + " expected=" + Write(m["expected"]) + " got=" + Write(m["actual"]));
                }
            }
        }
        return failed > 0 ? 1 : 0;
    }

    private static Dictionary<string, object?> RunFile(string path)
    {
        string name = Path.GetFileName(path);
        Dictionary<string, object?> doc;
        try
        {
            using var parsed = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8));
            doc = Plain(parsed.RootElement) as Dictionary<string, object?> ?? throw new VectorError(path + ": top level is not an object");
        }
        catch (Exception e) when (e is IOException or JsonException)
        {
            throw new VectorError(path + ": " + e.Message);
        }
        foreach (string field in new[] { "spec", "unicode", "module", "cases" })
        {
            if (!doc.ContainsKey(field)) throw new VectorError(path + ": missing '" + field + "'");
        }
        if (!Equals(doc["spec"], Text.SpecVersion())) throw new VectorError(path + ": spec " + doc["spec"] + " != port " + Text.SpecVersion());
        if (doc["cases"] is not List<object?> cases || cases.Count == 0) throw new VectorError(path + ": 'cases' must be a non-empty list");

        var mismatches = new List<Dictionary<string, object?>>();
        long passed = 0, xfail = 0;
        int index = 0;
        foreach (object? raw in cases)
        {
            index++;
            if (raw is not Dictionary<string, object?> c) throw new VectorError(path + ": case #" + index + " is not an object");
            foreach (string field in new[] { "fn", "in", "out" })
            {
                if (!c.ContainsKey(field)) throw new VectorError(path + ": case #" + index + " missing '" + field + "'");
            }
            string where = name + ": case #" + index;
            c.TryGetValue("opts", out object? opts);
            if (opts != null && opts is not Dictionary<string, object?>) throw new VectorError(where + ": 'opts' must be an object");
            object? actual;
            try
            {
                actual = ToPlain(Call(Convert.ToString(c["fn"])!, c["in"], (Dictionary<string, object?>?)opts ?? new(), where));
            }
            catch (VectorError)
            {
                throw;
            }
            catch (Exception e)
            {
                actual = "error: " + e.GetBaseException().GetType().Name + ": " + e.GetBaseException().Message;
            }
            if (DeepEquals(actual, c["out"]))
            {
                passed++;
            }
            else if (c.TryGetValue("xfail", out object? xf) && xf is true)
            {
                xfail++;
            }
            else
            {
                mismatches.Add(new Dictionary<string, object?>
                {
                    ["index"] = (long)index,
                    ["fn"] = c["fn"],
                    ["in"] = c["in"],
                    ["expected"] = c["out"],
                    ["actual"] = actual,
                    ["note"] = c.TryGetValue("note", out object? note) ? note : "",
                });
            }
        }
        return new Dictionary<string, object?>
        {
            ["module"] = doc["module"],
            ["file"] = name,
            ["total"] = (long)cases.Count,
            ["passed"] = passed,
            ["failed"] = (long)mismatches.Count,
            ["xfail"] = xfail,
            ["mismatches"] = mismatches,
        };
    }

    /// <summary>Vector option reader: keys use the spec's snake_case names; leftovers are a schema error.</summary>
    private sealed class Opts
    {
        private readonly Dictionary<string, object?> map;
        private readonly HashSet<string> used = new();
        private readonly string where;

        internal Opts(Dictionary<string, object?> map, string where)
        {
            this.map = map;
            this.where = where;
        }

        private T? Get<T>(string key, T? def)
        {
            used.Add(key);
            if (!map.TryGetValue(key, out object? v)) return def;
            if (v != null && v is not T) throw new VectorError(where + ": option '" + key + "' must be " + typeof(T).Name);
            return (T?)v;
        }

        internal bool Bool(string key, bool def) => Get<object>(key, def) is bool b ? b : def;

        internal string? Str(string key, string? def) => Get(key, def);

        internal int? Int(string key, int? def)
        {
            used.Add(key);
            if (!map.TryGetValue(key, out object? v)) return def;
            return v switch
            {
                null => null,
                long l => checked((int)l),
                _ => throw new VectorError(where + ": option '" + key + "' must be an integer"),
            };
        }

        internal CleanOptions Clean()
        {
            var d = CleanOptions.Default;
            return new CleanOptions
            {
                Form = Str("form", d.Form),
                CollapseSpaces = Bool("collapse_spaces", d.CollapseSpaces),
                Trim = Bool("trim", d.Trim),
                Directions = Bool("directions", d.Directions),
                KeepZwnj = Bool("keep_zwnj", d.KeepZwnj),
            };
        }

        internal void Done()
        {
            foreach (string key in map.Keys)
            {
                if (!used.Contains(key)) throw new VectorError(where + ": unknown option '" + key + "'");
            }
        }
    }

    private static string Str(object? input, string where) => input as string ?? throw new VectorError(where + ": 'in' must be a string");

    private static object? Call(string fn, object? input, Dictionary<string, object?> optMap, string where)
    {
        var o = new Opts(optMap, where);
        object? out_ = fn switch
        {
            "lower" => Text.Lower(Str(input, where)),
            "upper" => Text.Upper(Str(input, where)),
            "title" => Text.Title(Str(input, where)),
            "casefold" => Text.Casefold(Str(input, where), o.Bool("diacritics", false)),
            "fold" => Text.Fold(Str(input, where), o.Bool("diacritics", false)),
            "nfc" => Text.Nfc(Str(input, where)),
            "nfd" => Text.Nfd(Str(input, where)),
            "clean" => Text.Clean(Str(input, where), o.Clean()),
            "normalize" => Text.Normalize(Str(input, where), new NormalizeOptions
            {
                Mojibake = o.Bool("mojibake", false),
                Fold = o.Bool("fold", false),
                StripDiacritics = o.Bool("strip_diacritics", false),
                Clean = o.Clean(),
            }),
            "slug" => Text.Slug(Str(input, where), new SlugOptions
            {
                Sep = o.Str("sep", SlugOptions.Default.Sep)!,
                Keep = o.Str("keep", SlugOptions.Default.Keep)!,
                MaxLen = o.Int("max_len", SlugOptions.Default.MaxLen),
                MinLen = o.Int("min_len", SlugOptions.Default.MinLen) ?? 0,
                Clean = o.Clean(),
            }),
            "fix_mojibake" => Text.FixMojibake(Str(input, where)),
            "suffix" => input is List<object?> { Count: 2 } pair
                ? Text.Suffix(Str(pair[0], where), Str(pair[1], where), o.Bool("apostrophe", true))
                : throw new VectorError(where + ": suffix 'in' must be [word, kind]"),
            "numwords" => input switch
            {
                long l => Text.Numwords(l),
                double d => Text.Numwords(d),
                _ => Text.Numwords(Str(input, where)),
            },
            "search_key" => Text.SearchKey(Str(input, where)),
            "stem_f5" => Text.StemF5(Str(input, where)),
            "search_tokens" => Text.SearchTokens(Str(input, where)),
            "meilisearch_preset" => Text.MeilisearchPreset(),
            "tokenize" => Text.Tokenize(Str(input, where)),
            "stem" => Text.Stem(Str(input, where)),
            "deasciify" => Text.Deasciify(Str(input, where)),
            _ => throw new VectorError(where + ": unknown fn '" + fn + "'"),
        };
        o.Done();
        return out_;
    }

    private static object? ToPlain(object? v) => v switch
    {
        null or string or bool or long or double => v,
        int i => (long)i,
        Token t => new List<object?> { t.Text, (long)t.Start, (long)t.End, t.Kind },
        SearchToken t => new List<object?> { t.Display, t.Key, t.Stem },
        IDictionary d => d.Keys.Cast<object>().ToDictionary(k => (string)k, k => ToPlain(d[k])),
        IEnumerable e => e.Cast<object?>().Select(ToPlain).ToList(),
        _ => throw new InvalidOperationException("cannot compare " + v.GetType()),
    };

    private static bool DeepEquals(object? a, object? b) => (a, b) switch
    {
        (Dictionary<string, object?> x, Dictionary<string, object?> y) =>
            x.Count == y.Count && x.All(kv => y.TryGetValue(kv.Key, out object? v) && DeepEquals(kv.Value, v)),
        (List<object?> x, List<object?> y) => x.Count == y.Count && x.Zip(y).All(p => DeepEquals(p.First, p.Second)),
        _ => Equals(a, b),
    };

    private static object? Plain(JsonElement e) => e.ValueKind switch
    {
        JsonValueKind.Object => e.EnumerateObject().ToDictionary(p => p.Name, p => Plain(p.Value)),
        JsonValueKind.Array => e.EnumerateArray().Select(Plain).ToList(),
        JsonValueKind.String => e.GetString(),
        JsonValueKind.Number => e.GetRawText().IndexOfAny(new[] { '.', 'e', 'E' }) < 0 && e.TryGetInt64(out long n) ? (object)n : e.GetDouble(),
        JsonValueKind.True => true,
        JsonValueKind.False => false,
        _ => null,
    };

    private static readonly JsonWriterOptions WriterOptions = new() { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

    private static string Write(object? value)
    {
        using var stream = new MemoryStream();
        using (var w = new Utf8JsonWriter(stream, WriterOptions)) WriteValue(w, value);
        return Encoding.UTF8.GetString(stream.ToArray());
    }

    private static void WriteValue(Utf8JsonWriter w, object? v)
    {
        switch (v)
        {
            case null: w.WriteNullValue(); break;
            case string s: w.WriteStringValue(s); break;
            case bool b: w.WriteBooleanValue(b); break;
            case long l: w.WriteNumberValue(l); break;
            case int i: w.WriteNumberValue(i); break;
            case double d: w.WriteNumberValue(d); break;
            case IDictionary d:
                w.WriteStartObject();
                foreach (DictionaryEntry kv in d)
                {
                    w.WritePropertyName((string)kv.Key);
                    WriteValue(w, kv.Value);
                }
                w.WriteEndObject();
                break;
            case IEnumerable e:
                w.WriteStartArray();
                foreach (object? x in e) WriteValue(w, x);
                w.WriteEndArray();
                break;
            default: w.WriteStringValue(v.ToString()); break;
        }
    }
}

internal sealed class VectorError : Exception
{
    public VectorError(string message) : base(message) { }
}
