package io.github.akiciemir.trkit;

import java.util.Map;

/** Deniz Yüret's decision-list deasciifier (spec 09). */
final class Deasciify {
    private static final String CANDIDATES = "cCgGiIoOsSuU";
    private static final String TURKISH = "çÇğĞıİöÖşŞüÜ";
    private static final String RIGHT = "ccggiioossuu";
    private static final String LEFT = "CCGGIiOOSSUU";

    private Deasciify() {
    }

    static String deasciify(String s) {
        Map<String, Object> doc = DataStore.deasciify();
        int size = ((Long) doc.get("context_size")).intValue();
        @SuppressWarnings("unchecked")
        Map<String, Map<String, Object>> patterns = (Map<String, Map<String, Object>>) doc.get("patterns");
        int[] cps = s.codePoints().toArray();
        for (int i = 0; i < cps.length; i++) {
            int k = CANDIDATES.indexOf(cps[i]);
            if (k < 0) continue;
            String key = String.valueOf((char) Character.toLowerCase(cps[i]));
            boolean m = matches(patterns.get(key), context(cps, i, size), size);
            if (m != (cps[i] == 'I')) cps[i] = TURKISH.charAt(k);
        }
        return new String(cps, 0, cps.length);
    }

    private static char map(int c, String turkishTo) {
        if (c < 0x80 && Character.isLetter(c)) return (char) Character.toLowerCase(c);
        int t = TURKISH.indexOf(c);
        return t < 0 ? 0 : turkishTo.charAt(t);
    }

    private static String context(int[] cps, int point, int size) {
        char[] s = new char[2 * size + 1];
        java.util.Arrays.fill(s, ' ');
        s[size] = 'X';
        int i = size + 1;
        int index = point + 1;
        boolean space = false;
        while (i < s.length && !space && index < cps.length) {
            char x = map(cps[index], RIGHT);
            if (x == 0) {
                i++;
                space = true;
            } else {
                s[i++] = x;
                space = false;
            }
            index++;
        }
        int length = i;
        i = size - 1;
        index = point - 1;
        space = false;
        while (i >= 0 && index >= 0) {
            char x = map(cps[index], LEFT);
            if (x == 0) {
                if (!space) {
                    i--;
                    space = true;
                }
            } else {
                s[i--] = x;
                space = false;
            }
            index--;
        }
        return new String(s, 0, length);
    }

    private static boolean matches(Map<String, Object> patterns, String context, int size) {
        long rank = 2L * patterns.size();
        for (int start = 0; start <= size; start++) {
            for (int end = size + 1; end <= context.length(); end++) {
                Object r = patterns.get(context.substring(start, end));
                if (r != null) {
                    long v = (Long) r;
                    if (v != 0 && Math.abs(v) < Math.abs(rank)) rank = v;
                }
            }
        }
        return rank > 0;
    }
}
