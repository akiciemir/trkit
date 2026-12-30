package io.github.akiciemir.trkit;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Random;

/** Zero-dependency tests: java io.github.akiciemir.trkit.SelfTest [dataDir]. Exits 1 on any failure. */
public final class SelfTest {
    private static int checks;
    private static final List<String> failures = new ArrayList<>();

    private static void eq(Object expected, Object actual, String what) {
        checks++;
        if (!Objects.equals(expected, actual)) failures.add(what + ": expected " + expected + " got " + actual);
    }

    private static void ok(boolean cond, String what) {
        checks++;
        if (!cond) failures.add(what);
    }

    private static void throwsIae(Runnable r, String what) {
        checks++;
        try {
            r.run();
            failures.add(what + ": no IllegalArgumentException");
        } catch (IllegalArgumentException expected) {
            // expected
        }
    }

    public static void main(String[] args) throws Exception {
        Path data = Paths.get(args.length > 0 ? args[0] : "data");
        caseTests();
        normalizeTests();
        suffixTests();
        numberTests();
        contractTests();
        oddInputTests();
        searchTests();
        dataTests(data);
        properties();
        if (failures.isEmpty()) {
            System.out.println("SelfTest OK: " + checks + " checks");
            return;
        }
        failures.forEach(f -> System.out.println("FAIL " + f));
        System.out.println("SelfTest FAILED: " + failures.size() + "/" + checks);
        System.exit(1);
    }

    static void caseTests() {
        eq("ısparta", TrKit.lower("ISPARTA"), "lower ISPARTA");
        eq("ışık istanbul", TrKit.lower("IŞIK İSTANBUL"), "lower IŞIK İSTANBUL");
        eq("i", TrKit.lower("İ"), "lower İ");
        eq("İ", TrKit.upper("i̇"), "upper decomposed i + dot");
        eq("IŞIK", TrKit.upper("ışık"), "upper ışık");
        eq("İSTANBUL", TrKit.upper("istanbul"), "upper istanbul");
        eq("Ankara'nın Kitapları", TrKit.title("ankara'nın kitapları"), "title apostrophe");
        eq("Iğdır", TrKit.title("ığdır"), "title ığdır");
        eq("2026'da", TrKit.title("2026’da"), "title digit + curly apostrophe");
        eq("ı", TrKit.lower("I"), "P7 lower");
        eq("I", TrKit.upper("ı"), "P7 upper");
        eq("", TrKit.lower(""), "empty");
        throwsIae(() -> TrKit.lower(null), "lower(null)");
    }

    static void normalizeTests() {
        eq("ciglik-soleni-2026", TrKit.slug("Çığlık Şöleni 2026!"), "slug");
        eq("istanbulda-yagmur", TrKit.slug("İstanbul'da yağmur"), "slug apostrophe dropped");
        eq("a_b", TrKit.slug("a b", new TrKit.SlugOptions("_", "", null, 1, null)), "slug sep");
        eq("isik", TrKit.fold("IŞIK"), "fold");
        eq("cafe", TrKit.fold("café", true), "fold diacritics");
        eq("a b 'c' -", TrKit.clean("  a ​b  ’c’ — "), "clean");
        eq("ç", TrKit.fixMojibake("Ã§"), "mojibake ç");
        eq("çalışma", TrKit.fixMojibake(new String("çalışma".getBytes(StandardCharsets.UTF_8), java.nio.charset.Charset.forName("windows-1254"))), "mojibake cp1254");
        eq("isik", TrKit.normalize(" IŞIK ", new TrKit.NormalizeOptions(false, true, false, null)), "normalize fold");
        throwsIae(() -> TrKit.clean("x", new TrKit.CleanOptions("NFX", true, true, false, false)), "bad form");
        eq(List.of(new TrKit.Token("İstanbul'da", 0, 11, "word"), new TrKit.Token("1.000,50", 12, 20, "number"),
                new TrKit.Token(".", 20, 21, "punct")), TrKit.tokenize("İstanbul'da 1.000,50."), "tokenize");
        eq(List.of(new TrKit.Token("a", 0, 1, "word"), new TrKit.Token("😀", 2, 3, "punct")), TrKit.tokenize("a 😀"),
                "tokenize counts code points, not UTF-16 units");
        eq("kitap", TrKit.stem("KİTAPLARI"), "stem lowercases first");
        eq("", TrKit.stem(""), "stem empty");
        eq("Öpüşmeği çağrıştıran çatırtılar.", TrKit.deasciify("Opusmegi cagristiran catirtilar."), "deasciify");
        eq("zaten Türkçe yazılmış", TrKit.deasciify("zaten Türkçe yazılmış"), "deasciify keeps Turkish text");
    }

    static void suffixTests() {
        eq("kitabı", TrKit.suffix("kitap", SuffixKind.ACC), "kitap acc");
        eq("İstanbul'un", TrKit.suffix("İstanbul", "gen"), "P6 İstanbul gen");
        eq("İstanbul'u", TrKit.suffix("İstanbul", "acc"), "İstanbul acc");
        eq("Ankara'dan", TrKit.suffix("Ankara", "ablative"), "Ankara abl alias");
        eq("Ankaradan", TrKit.suffix("Ankara", "abl", false), "no apostrophe");
        eq("TBMM'ye", TrKit.suffix("TBMM", "dat"), "TBMM dat");
        eq("NATO'ya", TrKit.suffix("NATO", "dat"), "NATO dat");
        eq("2026'ya", TrKit.suffix("2026", "dat"), "number dat");
        eq("evler", TrKit.suffix("ev", SuffixKind.PLUR), "ev plur");
        eq(SuffixKind.PLUR, SuffixKind.parse("çoğul"), "alias çoğul");
        throwsIae(() -> TrKit.suffix("x", "foo"), "P7 invalid kind");
        throwsIae(() -> SuffixKind.parse(null), "null kind");
    }

    static void numberTests() {
        eq("kırk beş", TrKit.numwords(45), "45");
        eq("bin", TrKit.numwords(1000), "1000");
        eq("eksi yedi", TrKit.numwords(-7), "-7");
        eq("kırk beş", TrKit.numwords("45,5"), "45,5");
        eq("kırk beş", TrKit.numwords(45.9), "45.9");
        eq("dokuz yüz doksan dokuz milyon dokuz yüz doksan dokuz bin dokuz yüz doksan dokuz", TrKit.numwords(999_999_999), "max");
        throwsIae(() -> TrKit.numwords(1_000_000_000L), "range");
        throwsIae(() -> TrKit.numwords("abc"), "not a number");
    }

    static void contractTests() {
        String[][] numbers = {
            {"1.000", "bin"}, {"1.234,5", "bin iki yüz otuz dört"}, {"-1.000", "eksi bin"}, {"3.14", "üç"},
            {"1.00", "bir"}, {"-5", "eksi beş"}, {"+5", "beş"}, {"-0", "sıfır"}, {" 007 ", "yedi"},
        };
        for (String[] c : numbers) eq(c[1], TrKit.numwords(c[0]), "numwords " + c[0]);
        for (String bad : new String[] {"", "--5", "1.", ".5", "1..2", "1_000", "1e3", "٥", "𝟘", "- 5"}) {
            throwsIae(() -> TrKit.numwords(bad), "numwords rejects " + bad);
        }
        String[][] suffixes = {
            {"çan", "acc", "çanı"}, {"şu", "dat", "şuya"},
            {"örgü", "gen", "örgünün"}, {"örgü", "dat", "örgüye"}, {"örgü", "acc", "örgüyü"}, {"örgü", "poss", "örgüsü"},
            {"araba", "ins", "arabayla"}, {"Ankara", "eq", "Ankara'yla"}, {"6", "ins", "6'yla"}, {"ev", "ins", "evle"},
            {"Zonguldak", "gen", "Zonguldak'ın"}, {"Kerkük", "dat", "Kerkük'e"}, {"üç", "gen", "üçün"},
            {"kırk", "gen", "kırkın"}, {"ok", "acc", "oku"}, {"çelenk", "acc", "çelengi"}, {"kepenk", "gen", "kepengin"},
            {"YouTube", "gen", "YouTube'nin"}, {"McDonald", "gen", "McDonald'ın"}, {"İSTANBUL", "gen", "İSTANBUL'un"},
            {"TÜİK", "abl", "TÜİK'ten"}, {"KİTAP", "acc", "KİTAP'ı"}, {"Ahmet", "plur", "Ahmetler"},
            {"Türk", "plur", "Türkler"}, {"TÜİK", "plur", "TÜİK'ler"}, {"1980", "plur", "1980'ler"},
            {"NATO", "plur", "NATO'lar"}, {"Ankara", "dim", "Ankara'sılar"}, {"TÜİK", "dim", "TÜİK'iler"},
            {"6", "nom", "6"}, {"TBMM", "nom", "TBMM"}, {"6.", "gen", "6."},
            {"3.14", "nom", "3.14"}, {"1.000", "dat", "1.000'e"}, {"1.234,5", "gen", "1.234,5'ün"},
            {"-5", "gen", "-5'in"}, {"٥", "nom", "٥"},
        };
        for (String[] c : suffixes) eq(c[2], TrKit.suffix(c[0], c[1]), "suffix " + c[0] + " " + c[1]);
        eq("Zonguldakın", TrKit.suffix("Zonguldak", "gen", false), "no softening without apostrophe");
        eq("٥", TrKit.suffix("٥", "gen"), "non-ASCII digit is not a number");
    }

    static void oddInputTests() {
        String dots = "1" + ".1".repeat(20_000);
        eq("bir", TrKit.numwords(dots), "long dotted number");
        eq(dots + "'in", TrKit.suffix(dots, "gen"), "long dotted number suffix");
        String grouped = "1" + ".000".repeat(20_000);
        throwsIae(() -> TrKit.suffix(grouped, "gen"), "long grouped number is out of range");
        for (String bad : new String[] {"\"\\u-001\"", "\"\\u+041\"", "01", "1.", "-.5", "[".repeat(100_000)}) {
            throwsIae(() -> Json.parse(bad), "json " + bad.substring(0, Math.min(10, bad.length())));
        }
        eq(List.of("A", -0.5e2, 0L), Json.parse("[\"\\u0041\", -0.5E+2, -0]"), "json valid");
    }

    static void searchTests() {
        eq("isik", TrKit.searchKey("IŞIK"), "P5 IŞIK");
        eq("isik", TrKit.searchKey("ışık"), "P5 ışık");
        eq("istan", TrKit.stemF5("İstanbul"), "stem");
        eq(List.of(List.of("İstanbul'da", "istanbul'da", "istan")), TrKit.searchTokens("İstanbul'da"), "tokens");
        eq(TrKit.meilisearchPreset(), TrKit.meilisearchPreset(), "P6 preset deterministic");
    }

    static void dataTests(Path data) throws Exception {
        Map<String, Object> manifest = TrKit.dataManifest();
        String onDisk = Files.readString(data.resolve("MANIFEST.json"), StandardCharsets.UTF_8);
        eq(Json.parse(onDisk), manifest, "bundled MANIFEST.json equals data/MANIFEST.json");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> files = (List<Map<String, Object>>) manifest.get("files");
        eq(4, files.size(), "manifest lists four TOML files");
        for (Map<String, Object> f : files) {
            byte[] bytes = Files.readAllBytes(data.resolve((String) f.get("path")));
            eq(f.get("sha256"), sha256(bytes), "sha256 " + f.get("path"));
            eq(f.get("bytes"), (long) bytes.length, "bytes " + f.get("path"));
        }
        String version = Files.readString(data.resolve("VERSION"), StandardCharsets.UTF_8);
        ok(version.contains("manifest-sha256=" + sha256(onDisk.getBytes(StandardCharsets.UTF_8))), "VERSION pins MANIFEST.json hash");
        ok(version.contains("spec=" + TrKit.SPEC_VERSION), "VERSION spec");

        eq("çe", TrKit.letters().get("Ç"), "letters");
        eq("te be me me", TrKit.abbreviations().get("TBMM"), "abbreviations");
        ok(TrKit.stopwords().contains("ama"), "stopwords");
        ok(TrKit.dataPath().endsWith("/data/"), "dataPath " + TrKit.dataPath());
        throwsIae(() -> {
            try {
                TrKit.exceptions().put("x", 1);
            } catch (UnsupportedOperationException e) {
                throw new IllegalArgumentException(e);
            }
        }, "exceptions() is read-only");
        Map<String, Object> merged = TrKit.loadExceptions(Map.of("repair", Map.of("xx", "yy")));
        eq("yy", ((Map<?, ?>) merged.get("repair")).get("xx"), "loadExceptions merges");
        ok(((Map<?, ?>) merged.get("repair")).containsKey("Ä±"), "loadExceptions keeps existing keys");
        ok(!((Map<?, ?>) TrKit.exceptions().get("repair")).containsKey("xx"), "loadExceptions leaves the table alone");
    }

    private static String sha256(byte[] bytes) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
    }

    private static final String ALPHABET = "abcçdefgğhıijklmnoöprsştuüvyz"
            + "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"
            + "0123456789 '-.,_"
            + "​­’—İı̇";

    static List<String> corpus(int n) {
        Random rng = new Random(0xC0FFEE);
        List<String> out = new ArrayList<>(List.of("", "I", "İ", "ı", "i", "ISPARTA", "İSTANBUL", "ışık"));
        for (int k = 0; k < n; k++) {
            StringBuilder sb = new StringBuilder();
            int len = rng.nextInt(24);
            for (int j = 0; j < len; j++) sb.append(ALPHABET.charAt(rng.nextInt(ALPHABET.length())));
            out.add(sb.toString());
        }
        return out;
    }

    static void properties() {
        String turkish = "çğıöşüâîû";
        for (String s : corpus(400)) {
            String id = " for " + Json.write(s);
            String lo = TrKit.lower(s), up = TrKit.upper(s), cf = TrKit.casefold(s), cl = TrKit.clean(s);
            String fo = TrKit.fold(s), sl = TrKit.slug(s), key = TrKit.searchKey(s), stem = TrKit.stemF5(s);
            eq(lo, TrKit.lower(lo), "case P1" + id);
            eq(up, TrKit.upper(up), "upper idempotent" + id);
            eq(cf, TrKit.casefold(cf), "case P3" + id);
            eq(up, TrKit.upper(lo), "case P4" + id);
            eq(TrKit.title(s), TrKit.title(TrKit.title(s)), "case P5" + id);
            ok(up.indexOf('̇') < 0, "case P2" + id);
            eq(cl, TrKit.clean(cl), "normalize P1" + id);
            int[] cps = s.codePoints().toArray();
            boolean[] covered = new boolean[cps.length];
            int last = 0;
            for (TrKit.Token t : TrKit.tokenize(s)) {
                eq(t.text(), new String(cps, t.start(), t.end() - t.start()), "tokenize P1" + id);
                ok(t.start() >= last && t.end() > t.start(), "tokenize P2" + id);
                ok(!t.kind().equals("punct") || t.end() - t.start() == 1, "tokenize P4" + id);
                for (int k = t.start(); k < t.end(); k++) covered[k] = true;
                last = t.end();
            }
            for (int k = 0; k < cps.length; k++) {
                ok(covered[k] || TrKit.isSpace(cps[k]) || Character.getType(cps[k]) == Character.FORMAT, "tokenize P3" + id);
            }
            int[] de = TrKit.deasciify(s).codePoints().toArray();
            eq(cps.length, de.length, "deasciify keeps length" + id);
            for (int k = 0; k < Math.min(cps.length, de.length); k++) {
                ok(cps[k] == de[k] || "cgiosuCGIOSU".indexOf(cps[k]) >= 0, "deasciify only touches candidates" + id);
            }
            eq(fo, TrKit.fold(fo), "normalize P2" + id);
            eq(sl, TrKit.slug(sl), "normalize P3" + id);
            ok(sl.chars().allMatch(c -> c < 0x80), "slug ascii" + id);
            ok(sl.chars().noneMatch(c -> turkish.indexOf(c) >= 0) && fo.chars().noneMatch(c -> turkish.indexOf(c) >= 0), "normalize P4" + id);
            eq(fo, cf, "fold == casefold" + id);
            eq(key, TrKit.searchKey(key), "search P1/P3" + id);
            ok(key.chars().noneMatch(c -> turkish.indexOf(c) >= 0), "search P2" + id);
            eq(stem, TrKit.stemF5(stem), "search P4" + id);
            ok(TrKit.length(stem) <= Math.max(5, TrKit.length(key)), "search P7" + id);
            String word = s.replaceAll("[^\\p{L}]", "");
            if (!word.isEmpty()) {
                for (SuffixKind k : SuffixKind.values()) {
                    String a = TrKit.suffix(word, k);
                    ok(!a.isEmpty(), "suffix P4 " + k + id);
                    eq(a, TrKit.suffix(word, k), "suffix P8 " + k + id);
                }
            }
        }
        for (String s : corpus(150)) {
            String once = TrKit.fixMojibake(s);
            eq(once, TrKit.fixMojibake(once), "normalize P5 for " + Json.write(s));
        }
    }
}
