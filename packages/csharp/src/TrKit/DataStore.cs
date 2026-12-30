using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.IO;
using System.Text.Json;

namespace TrKit
{
    /// <summary>Loads the embedded JSON exports of the normative data files (spec 05).</summary>
    internal static class DataStore
    {
        internal const int MaxDataBytes = 2 * 1024 * 1024;
        internal const int MaxKeys = 100_000;

        private static readonly ConcurrentDictionary<string, IReadOnlyDictionary<string, object?>> Cache = new();

        private static readonly IReadOnlyDictionary<string, object?> Empty = new ReadOnlyDictionary<string, object?>(new Dictionary<string, object?>());

        internal static IReadOnlyDictionary<string, object?> Exceptions() => Doc("exceptions");

        internal static IReadOnlyDictionary<string, object?> Abbreviations() => Section(Doc("abbreviations"), "abbr");

        internal static IReadOnlyDictionary<string, object?> Deasciify() => Doc("deasciify");

        internal static IReadOnlyDictionary<string, string> Letters { get; } = LoadLetters();

        internal static IReadOnlyList<string> Stopwords { get; } = LoadStopwords();

        internal static IReadOnlyDictionary<string, object?> Manifest() => AsMap(Freeze(Json.Parse(Read("MANIFEST.json"))), "MANIFEST.json");

        internal static IReadOnlyDictionary<string, object?> UnicodeTables() => AsMap(Json.Parse(Read("nfc.json")), "nfc.json");

        internal static IReadOnlyDictionary<string, object?> Section(IReadOnlyDictionary<string, object?> table, string name) =>
            table.TryGetValue(name, out object? v) && v is IReadOnlyDictionary<string, object?> m ? m : Empty;

        private static IReadOnlyDictionary<string, string> LoadLetters()
        {
            var out_ = new Dictionary<string, string>();
            foreach (var (k, v) in Section(Doc("letters"), "letter")) out_[k] = (string)v!;
            return new ReadOnlyDictionary<string, string>(out_);
        }

        private static IReadOnlyList<string> LoadStopwords()
        {
            var out_ = new List<string>();
            if (Doc("stopwords.tr").TryGetValue("list", out object? v) && v is IReadOnlyList<object?> list)
            {
                foreach (object? w in list) out_.Add((string)w!);
            }
            return out_.AsReadOnly();
        }

        private static IReadOnlyDictionary<string, object?> Doc(string name) => Cache.GetOrAdd(name, Load);

        private static IReadOnlyDictionary<string, object?> Load(string name)
        {
            string file = name + ".json";
            var doc = AsMap(Json.Parse(Read(file)), file);
            if (!doc.ContainsKey("schema")) throw new InvalidDataException(file + ": missing 'schema' field (version mismatch)");
            if (doc.TryGetValue("spec", out object? spec) && spec is string sv && sv != Text.SpecVersionString)
            {
                throw new InvalidDataException(file + ": spec " + sv + " != port spec " + Text.SpecVersionString);
            }
            long keys = 0;
            foreach (object? v in doc.Values)
            {
                if (v is IReadOnlyDictionary<string, object?> m) keys += m.Count;
                if (v is IReadOnlyList<object?> l) keys += l.Count;
            }
            if (keys > MaxKeys) throw new InvalidDataException(file + ": " + keys + " keys exceeds the " + MaxKeys + " limit");
            return AsMap(Freeze(doc), file);
        }

        private static string Read(string file)
        {
            using Stream? s = typeof(DataStore).Assembly.GetManifestResourceStream("TrKit.data." + file);
            if (s == null) throw new InvalidDataException("missing embedded data file: " + file);
            if (s.Length > MaxDataBytes) throw new InvalidDataException(file + " exceeds " + MaxDataBytes + " bytes");
            using var reader = new StreamReader(s, new System.Text.UTF8Encoding(false, true));
            return reader.ReadToEnd();
        }

        private static IReadOnlyDictionary<string, object?> AsMap(object? value, string file) =>
            value as IReadOnlyDictionary<string, object?> ?? throw new InvalidDataException(file + ": top level is not an object");

        /// <summary>Deep read-only copy so the shared cache cannot be mutated by callers.</summary>
        internal static object? Freeze(object? value)
        {
            switch (value)
            {
                case IReadOnlyDictionary<string, object?> m:
                {
                    var out_ = new Dictionary<string, object?>(m.Count);
                    foreach (var (k, v) in m) out_[k] = Freeze(v);
                    return new ReadOnlyDictionary<string, object?>(out_);
                }
                case IReadOnlyList<object?> l:
                {
                    var out_ = new List<object?>(l.Count);
                    foreach (object? v in l) out_.Add(Freeze(v));
                    return out_.AsReadOnly();
                }
                default:
                    return value;
            }
        }

        /// <summary>Deep mutable copy: Dictionary and List all the way down.</summary>
        internal static object? Thaw(object? value)
        {
            switch (value)
            {
                case IReadOnlyDictionary<string, object?> m:
                {
                    var out_ = new Dictionary<string, object?>(m.Count);
                    foreach (var (k, v) in m) out_[k] = Thaw(v);
                    return out_;
                }
                case IReadOnlyList<object?> l:
                {
                    var out_ = new List<object?>(l.Count);
                    foreach (object? v in l) out_.Add(Thaw(v));
                    return out_;
                }
                default:
                    return value;
            }
        }
    }

    /// <summary>JSON to plain values: Dictionary, List, string, long, double, bool and null.</summary>
    internal static class Json
    {
        internal static object? Parse(string text)
        {
            using var doc = JsonDocument.Parse(text, new JsonDocumentOptions { MaxDepth = 64 });
            return Plain(doc.RootElement);
        }

        internal static object? Plain(JsonElement e)
        {
            switch (e.ValueKind)
            {
                case JsonValueKind.Object:
                {
                    var m = new Dictionary<string, object?>();
                    foreach (JsonProperty p in e.EnumerateObject()) m[p.Name] = Plain(p.Value);
                    return m;
                }
                case JsonValueKind.Array:
                {
                    var l = new List<object?>();
                    foreach (JsonElement v in e.EnumerateArray()) l.Add(Plain(v));
                    return l;
                }
                case JsonValueKind.String:
                    return e.GetString();
                case JsonValueKind.Number:
                    string raw = e.GetRawText();
                    return raw.IndexOfAny(new[] { '.', 'e', 'E' }) < 0 && e.TryGetInt64(out long n) ? (object)n : e.GetDouble();
                case JsonValueKind.True:
                    return true;
                case JsonValueKind.False:
                    return false;
                default:
                    return null;
            }
        }
    }
}
