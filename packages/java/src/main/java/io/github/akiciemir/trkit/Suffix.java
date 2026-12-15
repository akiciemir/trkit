package io.github.akiciemir.trkit;

import java.math.BigInteger;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Turkish noun suffix engine (spec 03); the exception table wins over the rules. */
final class Suffix {
    private Suffix() {}

    private static final String VOWELS = "aeıioöuüâîû";
    // The I of -(n)In and -I follows the last vowel with a/e lowered to ı/i; same order as VOWELS.
    private static final String I_BY_VOWEL = "ıiıiuüuüıiu";
    private static final String FRONT_VOWELS = "eiöüî";
    private static final String HARD_CONSONANTS = "fstkçşhp";

    private static final Pattern NUMBER = Pattern.compile("[+-]?\\d+(?:[.,]\\d+)*", Pattern.UNICODE_CHARACTER_CLASS);
    private static final Pattern ACRONYM = Pattern.compile("[A-Z]{2,}");
    private static final Pattern NON_LATIN = Pattern.compile("[^A-Za-z]+");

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

        Matcher m = NUMBER.matcher(base);
        if (m.lookingAt()) {
            String tail = word.substring(Math.min(m.end(), word.length()));
            return numberPath(original, m.group(), tail, kind, apostrophe, table);
        }

        String[] reading = reading(original);
        if (reading != null) return acronymPath(original, reading[0], kind, apostrophe, table, reading[1]);

        Object entry = section(table, "words").get(base);
        if (entry == null) entry = section(table, "words").get(TrKit.fold(base));
        if (entry instanceof Map && ((Map<?, ?>) entry).containsKey(kind.canonical())) {
            return restoreCase(String.valueOf(((Map<?, ?>) entry).get(kind.canonical())), original);
        }
        return restoreCase(rule(base, original, kind, apostrophe, table), original);
    }

    private static String rule(String base, String original, SuffixKind kind, boolean apostrophe, Map<String, Object> table) {
        int vowel = lastVowel(base);
        if (vowel < 0) return base;
        boolean front = FRONT_VOWELS.indexOf(vowel) >= 0;
        String a = front ? "e" : "a";
        boolean endsVowel = VOWELS.indexOf(last(base)) >= 0;
        boolean absorb = front && (vowel == 'ö' || vowel == 'ü');
        String mark = apostrophe && startsUpper(original) ? "'" : "";

        switch (kind) {
            case DIM: {
                // spec 03 P2: acc comes from the exception table when the word has one
                Object entry = section(table, "words").get(base);
                if (entry == null) entry = section(table, "words").get(TrKit.fold(base));
                String acc = entry instanceof Map && ((Map<?, ?>) entry).containsKey("acc")
                        ? String.valueOf(((Map<?, ?>) entry).get("acc"))
                        : rule(base, original, SuffixKind.ACC, apostrophe, table);
                return rule(TrKit.lower(acc), acc, SuffixKind.PLUR, apostrophe, table);
            }
            case NOM:
                return base;
            case PLUR: {
                Object doubled = section(table, "double_final").get(base);
                if (doubled instanceof String && !((String) doubled).isEmpty()) return restoreCase((String) doubled, original);
                return base + mark + "l" + a + "r";
            }
            case EQ:
            case INS:
                return base + mark + "l" + a;
            case ABL:
            case LOC: {
                String d = HARD_CONSONANTS.indexOf(last(base)) >= 0 ? "t" : "d";
                return base + mark + d + a + (kind == SuffixKind.ABL ? "n" : "");
            }
            default:
                break;
        }

        // gen / dat / acc: the buffer only appears after a vowel-final root.
        String buffer = absorb || !endsVowel ? "" : kind == SuffixKind.GEN ? "n" : kind == SuffixKind.DAT ? "y" : "s";
        Object exemptKinds = section(table, "softening_exempt").get(base);
        boolean exempt = exemptKinds instanceof List && ((List<?>) exemptKinds).contains(kind.canonical());
        String stem = !endsVowel && !exempt ? soften(base) : base;
        char i = I_BY_VOWEL.charAt(VOWELS.indexOf(vowel));

        if (kind == SuffixKind.GEN) return stem + mark + buffer + i + "n";
        if (kind == SuffixKind.DAT) return stem + mark + buffer + a;
        return stem + mark + buffer + i;
    }

    private static String numberPath(String original, String core, String tail, SuffixKind kind, boolean apostrophe,
                                     Map<String, Object> table) {
        if (!tail.isEmpty()) return original;
        String text = core.replace('.', ',');
        int comma = text.indexOf(',');
        String reading = TrKit.numwords(new BigInteger(TrKit.asciiDigits(comma >= 0 ? text.substring(0, comma) : text)));
        String last = reading.substring(reading.lastIndexOf(' ') + 1);
        String piece = rule(last, last, kind, apostrophe, table);
        String added = piece.startsWith(last) ? piece.substring(last.length()) : piece;
        String sign = "";
        String body = text;
        if (body.startsWith("+") || body.startsWith("-")) {
            sign = body.substring(0, 1);
            body = body.substring(1);
        }
        return sign + body + (apostrophe ? "'" : "") + added;
    }

    /** The reading whose last word decides the harmony, plus an optional explicit suffix. */
    private static String[] reading(String word) {
        String bare = NON_LATIN.matcher(word).replaceAll("");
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
        String added;
        if (override != null) {
            added = override;
        } else {
            String last = reading.substring(reading.lastIndexOf(' ') + 1);
            if (last.isEmpty()) return original;
            String piece = rule(last, last, kind, apostrophe, table);
            added = piece.startsWith(last) ? piece.substring(last.length()) : piece;
        }
        return original + (apostrophe ? "'" : "") + added;
    }

    private static String restoreCase(String form, String original) {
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
        return p < 0 ? word : word.substring(0, word.length() - 1) + "bcğ".charAt(p);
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
