package io.github.akiciemir.trkit;

import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/** Turkish noun suffix engine (spec 03); the exception table wins over the rules. */
final class Suffix {
    private Suffix() {}

    private static final String VOWELS = "aeıioöuüâîû";
    // The I of -(n)In and -I follows the last vowel with a/e lowered to ı/i; same order as VOWELS.
    private static final String I_BY_VOWEL = "ıiıiuüuüıiu";
    private static final String FRONT_VOWELS = "eiöüî";
    private static final String HARD_CONSONANTS = "fstkçşhp";

    private static final Pattern NUMBER_START = Pattern.compile("[+-]?[0-9]");
    private static final Pattern ACRONYM = Pattern.compile("[A-Z]{2,}");

    static String apply(String word, SuffixKind kind, boolean apostrophe) {
        if (kind == null) throw new IllegalArgumentException("suffix kind must not be null");
        word = TrKit.strip(TrKit.check(word, "suffix"), TrKit::isSpace);
        if (word.isEmpty()) return "";

        Map<String, Object> table = DataStore.exceptions();

        Object repaired = section(table, "repair").get(word);
        if (repaired instanceof String) word = (String) repaired;
        if (word.isEmpty()) return "";

        String original = word;
        String base = TrKit.lower(word);
        if (base.isEmpty()) return "";

        if (NUMBER_START.matcher(base).lookingAt()) {
            // anything after the number ("6.") keeps the input as it is
            return TrKit.isNumber(word) ? numberPath(original, kind, apostrophe, table) : original;
        }

        String[] reading = reading(original);
        if (reading != null) return acronymPath(original, reading[0], kind, apostrophe, table, reading[1]);

        kind = tableKind(kind, base);
        String known = innerCaps(original) ? null : wordForm(table, base, kind);
        if (known != null) return restoreCase(known, original);
        return restoreCase(rule(base, original, kind, apostrophe, table, false), original);
    }

    /** POSS equals ACC after a consonant, so the exception table keeps one form. */
    private static SuffixKind tableKind(SuffixKind kind, String base) {
        return kind == SuffixKind.POSS && VOWELS.indexOf(last(base)) < 0 ? SuffixKind.ACC : kind;
    }

    private static String wordForm(Map<String, Object> table, String base, SuffixKind kind) {
        Object entry = section(table, "words").get(base);
        if (!(entry instanceof Map) || !((Map<?, ?>) entry).containsKey(kind.canonical())) return null;
        return String.valueOf(((Map<?, ?>) entry).get(kind.canonical()));
    }

    /** The rules on a lower-case root; {@code reading} marks a number or acronym reading. */
    private static String rule(String base, String original, SuffixKind kind, boolean apostrophe, Map<String, Object> table,
                               boolean reading) {
        int vowel = lastVowel(base);
        if (vowel < 0 || kind == SuffixKind.NOM) return base;
        boolean front = FRONT_VOWELS.indexOf(vowel) >= 0;
        String a = front ? "e" : "a";
        boolean endsVowel = VOWELS.indexOf(last(base)) >= 0;
        boolean proper = startsUpper(original);
        boolean innerCaps = innerCaps(original);
        String mark = apostrophe && proper ? "'" : "";

        switch (kind) {
            case DIM: {
                // spec 03 P2: poss comes from the exception table when the word has one
                SuffixKind possKind = tableKind(SuffixKind.POSS, base);
                String poss = innerCaps || reading ? null : wordForm(table, base, possKind);
                if (poss == null) poss = rule(base, original, possKind, apostrophe, table, reading);
                return rule(poss, original, SuffixKind.PLUR, apostrophe, table, reading);
            }
            case PLUR: {
                Object doubled = innerCaps ? null : section(table, "double_final").get(base);
                if (doubled instanceof String && !((String) doubled).isEmpty()) return (String) doubled;
                // Türk -> Türkler, TÜİK -> TÜİK'ler
                if (!innerCaps || base.indexOf('\'') >= 0) mark = "";
                return base + mark + "l" + a + "r";
            }
            case EQ:
            case INS:
                return base + mark + (endsVowel ? "y" : "") + "l" + a;
            case ABL:
            case LOC: {
                String d = HARD_CONSONANTS.indexOf(last(base)) >= 0 ? "t" : "d";
                return base + mark + d + a + (kind == SuffixKind.ABL ? "n" : "");
            }
            default:
                break;
        }

        // gen / dat / acc / poss: the buffer only appears after a vowel-final root.
        String buffer = !endsVowel ? "" : kind == SuffixKind.GEN ? "n" : kind == SuffixKind.POSS ? "s" : "y";
        Object exemptKinds = section(table, "softening_exempt").get(base);
        boolean exempt = proper || reading
                || exemptKinds instanceof List && ((List<?>) exemptKinds).contains(kind.canonical());
        String stem = endsVowel || exempt ? base : soften(base);
        char i = I_BY_VOWEL.charAt(VOWELS.indexOf(vowel));

        if (kind == SuffixKind.GEN) return stem + mark + buffer + i + "n";
        if (kind == SuffixKind.DAT) return stem + mark + buffer + a;
        return stem + mark + buffer + i;
    }

    private static String numberPath(String number, SuffixKind kind, boolean apostrophe, Map<String, Object> table) {
        String reading = TrKit.numwords(number);
        return number + added(reading, kind, apostrophe, table);
    }

    /** What the kind appends to the last word of a reading, apostrophe included. */
    private static String added(String reading, SuffixKind kind, boolean apostrophe, Map<String, Object> table) {
        String last = reading.substring(reading.lastIndexOf(' ') + 1);
        String added = rule(last, last, kind, apostrophe, table, true).substring(last.length());
        return apostrophe && !added.isEmpty() ? "'" + added : added;
    }

    /** The reading whose last word decides the harmony, plus an optional explicit suffix. */
    private static String[] reading(String word) {
        StringBuilder letters = new StringBuilder(word.length());
        TrKit.nfc(word).codePoints().filter(Character::isLetter).forEach(letters::appendCodePoint);
        String bare = letters.toString();
        Map<String, Object> abbr = DataStore.abbreviations();
        Object known = abbr.get(bare);
        if (!truthy(known)) known = abbr.get(word);
        String override = null;
        if (known instanceof Map) {
            Object o = ((Map<?, ?>) known).get("suffix");
            override = truthy(o) ? String.valueOf(o) : null;
            known = ((Map<?, ?>) known).get("reading");
        }
        if (truthy(known)) return new String[] {String.valueOf(known), override};
        if (ACRONYM.matcher(bare).matches()) {
            String last = DataStore.letters().get(bare.substring(bare.length() - 1));
            if (last != null && !last.isEmpty()) return new String[] {last, null};
        }
        return null;
    }

    private static String acronymPath(String original, String reading, SuffixKind kind, boolean apostrophe,
                                      Map<String, Object> table, String override) {
        if (override != null) return original + (apostrophe ? "'" : "") + override;
        return original + added(reading, kind, apostrophe, table);
    }

    /** An upper-case letter after the first one: {@code McDonald}, {@code İSTANBUL}. */
    private static boolean innerCaps(String word) {
        String s = TrKit.nfc(word);
        if (s.isEmpty()) return false;
        String tail = s.substring(Character.charCount(s.codePointAt(0)));
        return !TrKit.lower(tail).equals(tail);
    }

    private static String restoreCase(String form, String original) {
        if (innerCaps(original)) {
            String source = TrKit.nfc(original), base = TrKit.lower(original);
            if (TrKit.length(source) == TrKit.length(base)) {
                int kept = 0;
                while (kept < form.length() && kept < base.length() && form.codePointAt(kept) == base.codePointAt(kept)) {
                    kept += Character.charCount(form.codePointAt(kept));
                }
                return source.substring(0, source.offsetByCodePoints(0, form.codePointCount(0, kept))) + form.substring(kept);
            }
        }
        if (startsUpper(original) && !form.isEmpty()) {
            int n = Character.charCount(form.codePointAt(0));
            return TrKit.upper(form.substring(0, n)) + form.substring(n);
        }
        return form;
    }

    private static boolean startsUpper(String s) {
        return !s.isEmpty() && Character.isUpperCase(s.codePointAt(0));
    }

    private static int lastVowel(String word) {
        for (int i = word.length(); i > 0; ) {
            int c = word.codePointBefore(i);
            if (VOWELS.indexOf(c) >= 0) return c;
            i -= Character.charCount(c);
        }
        return -1;
    }

    private static int last(String word) {
        return word.isEmpty() ? -1 : word.codePointBefore(word.length());
    }

    private static String soften(String word) {
        int p = "pçk".indexOf(last(word));
        // one-syllable roots keep the consonant (üç -> üçün)
        if (p < 0 || word.chars().filter(c -> VOWELS.indexOf(c) >= 0).count() < 2) return word;
        return word.substring(0, word.length() - 1) + (word.endsWith("nk") ? 'g' : "bcğ".charAt(p));
    }

    private static Map<?, ?> section(Map<String, Object> table, String name) {
        Object v = table.get(name);
        return v instanceof Map ? (Map<?, ?>) v : Map.of();
    }

    private static boolean truthy(Object o) {
        if (o == null) return false;
        if (o instanceof String) return !((String) o).isEmpty();
        if (o instanceof Map) return !((Map<?, ?>) o).isEmpty();
        return true;
    }
}
