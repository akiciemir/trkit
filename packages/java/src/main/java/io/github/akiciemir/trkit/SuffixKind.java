package io.github.akiciemir.trkit;

import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/** Noun suffix kinds and their accepted aliases (spec 03 section 2). */
public enum SuffixKind {
    NOM("nominal", "isim"),
    GEN("genitive", "ilgi", "genel"),
    DAT("dative", "yönelme", "hedef"),
    ABL("ablative", "ayrilma", "çıkma"),
    LOC("locative", "bulunma"),
    EQ("equative", "esitlik"),
    INS("instrumental", "arac"),
    ACC("accusative", "belirtme"),
    /** Third person singular possessive: arabası, evi. */
    POSS("possessive", "iyelik"),
    PLUR("plural", "cogul", "çoğul"),
    DIM;

    private final List<String> aliases;

    SuffixKind(String... aliases) {
        this.aliases = List.of(aliases);
    }

    private static final Map<String, SuffixKind> LOOKUP = new HashMap<>();

    static {
        for (SuffixKind k : values()) {
            LOOKUP.put(k.canonical(), k);
            for (String a : k.aliases) LOOKUP.put(a, k);
        }
    }

    /** Lowercase canonical name used by the spec and the vectors, e.g. {@code "acc"}. */
    public String canonical() {
        return name().toLowerCase(java.util.Locale.ROOT);
    }

    public List<String> aliases() {
        return aliases;
    }

    /** Canonical name or alias to kind; an unknown name throws, it is never guessed. */
    public static SuffixKind parse(String kind) {
        if (kind == null) throw new IllegalArgumentException("suffix kind must be a string, got null");
        SuffixKind k = LOOKUP.get(kind);
        if (k == null) {
            String expected = Arrays.stream(values()).map(SuffixKind::canonical).sorted().collect(Collectors.joining(", "));
            throw new IllegalArgumentException("unknown suffix kind '" + kind + "'; expected one of " + expected);
        }
        return k;
    }
}
