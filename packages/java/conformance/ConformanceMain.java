package io.github.akiciemir.trkit;

import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * trkit conformance runner (spec 06 section 3).
 *
 * <pre>java io.github.akiciemir.trkit.ConformanceMain [--data DIR] [--module NAME]... [--json] [--quiet]</pre>
 *
 * Exit 0: every record matched or was xfail. Exit 1: a real mismatch. Exit 2: unreadable vectors,
 * schema error or version mismatch.
 */
public final class ConformanceMain {
    private static final PrintStream OUT = new PrintStream(new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8);
    private static final PrintStream ERR = new PrintStream(new FileOutputStream(FileDescriptor.err), true, StandardCharsets.UTF_8);

    static final class VectorError extends RuntimeException {
        private static final long serialVersionUID = 1L;

        VectorError(String msg) {
            super(msg);
        }
    }

    public static void main(String[] args) {
        System.exit(run(args));
    }

    static int run(String[] args) {
        Path data = null;
        Set<String> modules = new HashSet<>();
        boolean json = false, quiet = false;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--data":
                case "--module":
                    if (i + 1 >= args.length) {
                        ERR.println(args[i] + " needs a value");
                        return 2;
                    }
                    if (args[i].equals("--data")) data = Paths.get(args[++i]);
                    else modules.add(args[++i]);
                    break;
                case "--json": json = true; break;
                case "--quiet": quiet = true; break;
                default:
                    ERR.println("unknown argument: " + args[i]);
                    return 2;
            }
        }
        if (data == null) data = Files.isDirectory(Paths.get("data")) ? Paths.get("data") : Paths.get("packages", "java", "data");
        if (!Files.isDirectory(data)) {
            ERR.println("data directory not found: " + data);
            return 2;
        }

        List<Path> paths = new ArrayList<>();
        Path vectors = data.resolve("vectors");
        if (Files.isDirectory(vectors)) {
            try (Stream<Path> s = Files.list(vectors)) {
                paths = s.filter(p -> p.getFileName().toString().endsWith(".json"))
                        // suffix.corpus.json is repo-only (PLAN §10), not a conformance vector
                        .filter(p -> !p.getFileName().toString().equals("suffix.corpus.json"))
                        .sorted().collect(Collectors.toList());
            } catch (IOException e) {
                ERR.println(vectors + ": " + e.getMessage());
                return 2;
            }
        }
        if (!modules.isEmpty()) paths.removeIf(p -> !modules.contains(stem(p)));
        if (paths.isEmpty()) {
            ERR.println("no vector files selected");
            return 2;
        }

        List<Map<String, Object>> reports = new ArrayList<>();
        try {
            for (Path p : paths) reports.add(runFile(p));
        } catch (VectorError e) {
            ERR.println(e.getMessage());
            return 2;
        }

        long failed = 0, total = 0, xfail = 0;
        for (Map<String, Object> r : reports) {
            failed += (long) r.get("failed");
            total += (long) r.get("total");
            xfail += (long) r.get("xfail");
        }

        if (json) {
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("spec", TrKit.specVersion());
            payload.put("unicode", TrKit.unicodeVersion());
            payload.put("total", total);
            payload.put("passed", total - failed);
            payload.put("failed", failed);
            payload.put("xfail", xfail);
            payload.put("files", reports);
            OUT.println(Json.write(payload));
        } else if (!quiet) {
            for (Map<String, Object> r : reports) {
                long f = (long) r.get("failed"), x = (long) r.get("xfail");
                String line = (f == 0 ? "PASS " : "FAIL ") + r.get("file") + " " + r.get("passed") + "/" + r.get("total");
                if (x > 0) line += " (" + x + " xfail)";
                if (f > 0) line += " (" + f + " mismatch)";
                OUT.println(line);
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> mismatches = (List<Map<String, Object>>) r.get("mismatches");
                for (Map<String, Object> m : mismatches.subList(0, Math.min(20, mismatches.size()))) {
                    OUT.println("  #" + m.get("index") + "  " + m.get("fn") + "  in=" + Json.write(m.get("in"))
                            + " expected=" + Json.write(m.get("expected")) + " got=" + Json.write(m.get("actual")));
                }
            }
        }
        return failed > 0 ? 1 : 0;
    }

    private static String stem(Path p) {
        String name = p.getFileName().toString();
        return name.substring(0, name.length() - ".json".length());
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> runFile(Path path) {
        Map<String, Object> doc;
        try {
            Object parsed = Json.parse(Files.readString(path, StandardCharsets.UTF_8));
            if (!(parsed instanceof Map)) throw new VectorError(path + ": top level is not an object");
            doc = (Map<String, Object>) parsed;
        } catch (IOException | IllegalArgumentException e) {
            throw new VectorError(path + ": " + e.getMessage());
        }
        for (String field : new String[] {"spec", "unicode", "module", "cases"}) {
            if (!doc.containsKey(field)) throw new VectorError(path + ": missing '" + field + "'");
        }
        if (!TrKit.specVersion().equals(doc.get("spec"))) {
            throw new VectorError(path + ": spec " + doc.get("spec") + " != port " + TrKit.specVersion());
        }
        if (!(doc.get("cases") instanceof List) || ((List<?>) doc.get("cases")).isEmpty()) {
            throw new VectorError(path + ": 'cases' must be a non-empty list");
        }

        List<Object> cases = (List<Object>) doc.get("cases");
        List<Map<String, Object>> mismatches = new ArrayList<>();
        long passed = 0, xfail = 0;
        int index = 0;
        for (Object raw : cases) {
            index++;
            if (!(raw instanceof Map)) throw new VectorError(path + ": case #" + index + " is not an object");
            Map<String, Object> c = (Map<String, Object>) raw;
            for (String field : new String[] {"fn", "in", "out"}) {
                if (!c.containsKey(field)) throw new VectorError(path + ": case #" + index + " missing '" + field + "'");
            }
            String where = path.getFileName() + ": case #" + index;
            Object opts = c.get("opts");
            if (opts != null && !(opts instanceof Map)) throw new VectorError(where + ": 'opts' must be an object");
            Object actual;
            try {
                actual = Json.parse(Json.write(call(String.valueOf(c.get("fn")), c.get("in"),
                        opts == null ? Map.of() : (Map<String, Object>) opts, where)));
            } catch (VectorError e) {
                throw e;
            } catch (RuntimeException e) {
                actual = "error: " + e;
            }
            if (Objects.equals(actual, c.get("out"))) {
                passed++;
            } else if (Boolean.TRUE.equals(c.get("xfail"))) {
                xfail++;
            } else {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("index", (long) index);
                m.put("fn", c.get("fn"));
                m.put("in", c.get("in"));
                m.put("expected", c.get("out"));
                m.put("actual", actual);
                m.put("note", c.getOrDefault("note", ""));
                mismatches.add(m);
            }
        }

        Map<String, Object> report = new LinkedHashMap<>();
        report.put("module", doc.get("module"));
        report.put("file", path.getFileName().toString());
        report.put("total", (long) cases.size());
        report.put("passed", passed);
        report.put("failed", (long) mismatches.size());
        report.put("xfail", xfail);
        report.put("mismatches", mismatches);
        return report;
    }

    /** Vector option reader: keys use the spec's snake_case names; leftovers are a schema error. */
    private static final class Opts {
        private final Map<String, Object> map;
        private final Set<String> used = new HashSet<>();
        private final String where;

        Opts(Map<String, Object> map, String where) {
            this.map = map;
            this.where = where;
        }

        private Object get(String key, Class<?> type) {
            used.add(key);
            Object v = map.get(key);
            if (v != null && !type.isInstance(v)) throw new VectorError(where + ": option '" + key + "' must be " + type.getSimpleName());
            return v;
        }

        boolean bool(String key, boolean def) {
            Object v = get(key, Boolean.class);
            return v == null ? def : (Boolean) v;
        }

        String str(String key, String def) {
            Object v = get(key, String.class);
            return map.containsKey(key) ? (String) v : def;
        }

        Integer integer(String key, Integer def) {
            Object v = get(key, Long.class);
            return map.containsKey(key) ? (v == null ? null : Math.toIntExact((Long) v)) : def;
        }

        TrKit.CleanOptions clean() {
            TrKit.CleanOptions d = TrKit.CleanOptions.DEFAULT;
            return new TrKit.CleanOptions(str("form", d.form()), bool("collapse_spaces", d.collapseSpaces()),
                    bool("trim", d.trim()), bool("directions", d.directions()), bool("keep_zwnj", d.keepZwnj()));
        }

        void done() {
            for (String key : map.keySet()) {
                if (!used.contains(key)) throw new VectorError(where + ": unknown option '" + key + "'");
            }
        }
    }

    private static String text(Object in, String where) {
        if (!(in instanceof String)) throw new VectorError(where + ": 'in' must be a string");
        return (String) in;
    }

    static Object call(String fn, Object in, Map<String, Object> optMap, String where) {
        Opts o = new Opts(optMap, where);
        Object out;
        switch (fn) {
            case "lower": out = TrKit.lower(text(in, where)); break;
            case "upper": out = TrKit.upper(text(in, where)); break;
            case "title": out = TrKit.title(text(in, where)); break;
            case "casefold": out = TrKit.casefold(text(in, where), o.bool("diacritics", false)); break;
            case "fold": out = TrKit.fold(text(in, where), o.bool("diacritics", false)); break;
            case "nfc": out = TrKit.nfc(text(in, where)); break;
            case "nfd": out = TrKit.nfd(text(in, where)); break;
            case "clean": out = TrKit.clean(text(in, where), o.clean()); break;
            case "normalize":
                out = TrKit.normalize(text(in, where), new TrKit.NormalizeOptions(o.bool("mojibake", false),
                        o.bool("fold", false), o.bool("strip_diacritics", false), o.clean()));
                break;
            case "slug": {
                TrKit.SlugOptions d = TrKit.SlugOptions.DEFAULT;
                out = TrKit.slug(text(in, where), new TrKit.SlugOptions(o.str("sep", d.sep()), o.str("keep", d.keep()),
                        o.integer("max_len", d.maxLen()), o.integer("min_len", d.minLen()), o.clean()));
                break;
            }
            case "fix_mojibake": out = TrKit.fixMojibake(text(in, where)); break;
            case "suffix": {
                if (!(in instanceof List) || ((List<?>) in).size() != 2) throw new VectorError(where + ": suffix 'in' must be [word, kind]");
                List<?> pair = (List<?>) in;
                out = TrKit.suffix(text(pair.get(0), where), text(pair.get(1), where), o.bool("apostrophe", true));
                break;
            }
            case "numwords":
                if (in instanceof Long) out = TrKit.numwords((long) (Long) in);
                else if (in instanceof Double) out = TrKit.numwords((double) (Double) in);
                else out = TrKit.numwords(text(in, where));
                break;
            case "search_key": out = TrKit.searchKey(text(in, where)); break;
            case "stem_f5": out = TrKit.stemF5(text(in, where)); break;
            case "search_tokens": out = TrKit.searchTokens(text(in, where)); break;
            case "meilisearch_preset": out = TrKit.meilisearchPreset(); break;
            case "tokenize": {
                List<Object> tokens = new ArrayList<>();
                for (TrKit.Token t : TrKit.tokenize(text(in, where))) {
                    tokens.add(List.of(t.text(), (long) t.start(), (long) t.end(), t.kind()));
                }
                out = tokens;
                break;
            }
            case "stem": out = TrKit.stem(text(in, where)); break;
            case "deasciify": out = TrKit.deasciify(text(in, where)); break;
            default: throw new VectorError(where + ": unknown fn '" + fn + "'");
        }
        o.done();
        return out;
    }
}
