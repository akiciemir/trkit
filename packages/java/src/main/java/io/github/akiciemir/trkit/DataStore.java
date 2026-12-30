package io.github.akiciemir.trkit;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** Loads the bundled JSON exports of the normative data files (spec 05). */
final class DataStore {
    static final int MAX_DATA_BYTES = 2 * 1024 * 1024;
    static final int MAX_KEYS = 100_000;
    static final String DIR = "data/";

    private static final Map<String, Map<String, Object>> CACHE = new ConcurrentHashMap<>();

    private DataStore() {}

    static Map<String, Object> exceptions() {
        return doc("exceptions");
    }

    @SuppressWarnings("unchecked")
    static Map<String, String> letters() {
        return (Map<String, String>) doc("letters").getOrDefault("letter", Map.of());
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> abbreviations() {
        return (Map<String, Object>) doc("abbreviations").getOrDefault("abbr", Map.of());
    }

    @SuppressWarnings("unchecked")
    static List<String> stopwords() {
        return (List<String>) doc("stopwords.tr").getOrDefault("list", List.of());
    }

    static Map<String, Object> deasciify() {
        return doc("deasciify");
    }

    static Map<String, Object> manifest() {
        return asMap(freeze(Json.parse(read("MANIFEST.json"))), "MANIFEST.json");
    }

    static String location() {
        URL url = DataStore.class.getResource(DIR + "MANIFEST.json");
        if (url == null) throw new IllegalStateException("missing bundled data: MANIFEST.json");
        String s = url.toString();
        return s.substring(0, s.length() - "MANIFEST.json".length());
    }

    private static Map<String, Object> doc(String name) {
        return CACHE.computeIfAbsent(name, DataStore::load);
    }

    private static Map<String, Object> load(String name) {
        String file = name + ".json";
        Map<String, Object> doc = asMap(Json.parse(read(file)), file);
        if (!doc.containsKey("schema")) {
            throw new IllegalStateException(file + ": missing 'schema' field (version mismatch)");
        }
        Object spec = doc.get("spec");
        if (spec != null && !TrKit.SPEC_VERSION.equals(spec)) {
            System.getLogger("io.github.akiciemir.trkit").log(System.Logger.Level.WARNING,
                    file + ": spec " + spec + " != port spec " + TrKit.SPEC_VERSION);
        }
        long keys = 0;
        for (Object v : doc.values()) {
            if (v instanceof Map) keys += ((Map<?, ?>) v).size();
            if (v instanceof List) keys += ((List<?>) v).size();
        }
        if (keys > MAX_KEYS) throw new IllegalStateException(file + ": " + keys + " keys exceeds the " + MAX_KEYS + " limit");
        return asMap(freeze(doc), file);
    }

    private static String read(String file) {
        try (InputStream in = DataStore.class.getResourceAsStream(DIR + file)) {
            if (in == null) throw new IllegalStateException("missing data file: " + file);
            byte[] bytes = in.readNBytes(MAX_DATA_BYTES + 1);
            if (bytes.length > MAX_DATA_BYTES) throw new IllegalStateException(file + " exceeds " + MAX_DATA_BYTES + " bytes");
            return new String(bytes, StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asMap(Object value, String file) {
        if (!(value instanceof Map)) throw new IllegalStateException(file + ": top level is not an object");
        return (Map<String, Object>) value;
    }

    /** Deep read-only view so the shared cache cannot be mutated by callers. */
    static Object freeze(Object value) {
        if (value instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            ((Map<?, ?>) value).forEach((k, v) -> out.put((String) k, freeze(v)));
            return Collections.unmodifiableMap(out);
        }
        if (value instanceof List) {
            List<Object> out = new ArrayList<>();
            for (Object v : (List<?>) value) out.add(freeze(v));
            return Collections.unmodifiableList(out);
        }
        return value;
    }
}
