package io.github.akiciemir.trkit;

import java.math.BigInteger;
import java.nio.ByteBuffer;
import java.nio.CharBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.IntPredicate;
import java.util.regex.Pattern;

/**
 * Turkish text hygiene: casing, cleaning, folding, slugs, mojibake repair,
 * noun suffixes, number readings and search keys (trkit spec 1.0.0).
 *
 * <p>Every function is pure, returns {@code ""} for {@code ""} and throws
 * {@link IllegalArgumentException} for {@code null} or an invalid option.
 */
public final class TrKit {
    public static final String SPEC_VERSION = "1.0.0";
    public static final String SPEC_UNICODE_VERSION = "16.0.0";
    public static final long MAX_NUMBER = 999_999_999L;

    /** The apostrophe set {@link #title} collapses to U+0027 (spec 01 section 2.6). */
    public static final String APOSTROPHES = "'’ʼ‘´`";

    private TrKit() {}

    /** Options of {@link #clean}; {@code form} may be null to skip Unicode normalisation. */
    public record CleanOptions(String form, boolean collapseSpaces, boolean trim, boolean directions, boolean keepZwnj) {
        public static final CleanOptions DEFAULT = new CleanOptions("NFC", true, true, false, false);
    }

    /** Options of {@link #slug}; {@code maxLen} null means unlimited. */
    public record SlugOptions(String sep, String keep, Integer maxLen, int minLen, CleanOptions clean) {
        public static final SlugOptions DEFAULT = new SlugOptions("-", "", null, 1, CleanOptions.DEFAULT);

        public SlugOptions {
            if (sep == null) throw new IllegalArgumentException("slug sep must not be null");
            if (maxLen != null && maxLen < 0) throw new IllegalArgumentException("slug maxLen must be >= 0");
            if (keep == null) keep = "";
            if (clean == null) clean = CleanOptions.DEFAULT;
        }
    }

    /** Options of {@link #normalize}. */
    public record NormalizeOptions(boolean mojibake, boolean fold, boolean stripDiacritics, CleanOptions clean) {
        public static final NormalizeOptions DEFAULT = new NormalizeOptions(false, false, false, CleanOptions.DEFAULT);

        public NormalizeOptions {
            if (clean == null) clean = CleanOptions.DEFAULT;
        }
    }

    // ---------------------------------------------------------------- meta

    public static String specVersion() {
        return SPEC_VERSION;
    }

    /** Unicode version of the running JDK's character tables. */
    public static String unicodeVersion() {
        int v = Runtime.version().feature();
        if (v >= 24) return "16.0.0";
        if (v >= 22) return "15.1.0";
        if (v >= 20) return "15.0.0";
        if (v >= 18) return "14.0.0";
        return "13.0.0";
    }

    // ---------------------------------------------------------------- case (spec 01)

    public static String nfc(String s) {
        return Normalizer.normalize(check(s, "nfc"), Normalizer.Form.NFC);
    }

    public static String nfd(String s) {
        return Normalizer.normalize(check(s, "nfd"), Normalizer.Form.NFD);
    }

    // NFC does not recompose i + U+0307 into U+0130, so do that one composition here.
    private static String nfcTr(String s) {
        return nfc(s).replace("i̇", "İ");
    }

    /** {@code I -> ı}, {@code İ -> i}, everything else the standard lowercase. */
    public static String lower(String s) {
        if (check(s, "lower").isEmpty()) return "";
        // dropping U+0307 can expose a composable pair (spec 01 section 2.7)
        return nfc(finalSigma(nfcTr(s).replace("I", "ı").replace("İ", "i")).toLowerCase(Locale.ROOT).replace("̇", ""));
    }

    // Java's Final_Sigma context differs from Python's for some neighbours ("Σ²"), so resolve Σ first.
    private static String finalSigma(String s) {
        if (s.indexOf('Σ') < 0) return s;
        int[] cps = s.codePoints().toArray();
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < cps.length; i++) {
            int c = cps[i];
            if (c == 0x03a3) {
                int j = i - 1;
                while (j >= 0 && caseIgnorable(cps[j])) j--;
                boolean last = j >= 0 && cased(cps[j]);
                if (last) {
                    j = i + 1;
                    while (j < cps.length && caseIgnorable(cps[j])) j++;
                    last = j == cps.length || !cased(cps[j]);
                }
                c = last ? 0x03c2 : 0x03c3;
            }
            sb.appendCodePoint(c);
        }
        return sb.toString();
    }

    private static boolean cased(int c) {
        return Character.isUpperCase(c) || Character.isLowerCase(c) || Character.isTitleCase(c);
    }

    // shortcut: Case_Ignorable from general categories plus the Word_Break MidLetter/MidNumLet/Single_Quote set.
    private static boolean caseIgnorable(int c) {
        switch (Character.getType(c)) {
            case Character.NON_SPACING_MARK:
            case Character.ENCLOSING_MARK:
            case Character.FORMAT:
            case Character.MODIFIER_LETTER:
            case Character.MODIFIER_SYMBOL:
                return true;
            default:
                return "'.:··՟״‘’․‧︓﹒﹕＇．：".indexOf(c) >= 0;
        }
    }

    /** {@code i -> İ}, {@code ı -> I}, everything else the standard uppercase. */
    public static String upper(String s) {
        if (check(s, "upper").isEmpty()) return "";
        // spec 01 P4 holds by construction: upper works on lower's output
        return nfc(lower(s).replace("i", "İ").replace("ı", "I").toUpperCase(Locale.ROOT).replace("̇", ""));
    }

    /** Title case that does not uppercase after an apostrophe or a digit. */
    public static String title(String s) {
        if (check(s, "title").isEmpty()) return "";
        StringBuilder out = new StringBuilder();
        boolean atStart = true;
        for (int c : nfcTr(s).codePoints().toArray()) {
            if (APOSTROPHES.indexOf(c) >= 0) {
                out.append('\'');
                atStart = false;
            } else if (c == 0x0307) {
                continue;
            } else if (isMark(c)) {
                out.appendCodePoint(c); // a combining mark belongs to the letter before it
            } else if (!Character.isLetter(c)) {
                out.appendCodePoint(c);
                atStart = !isDigit(c);
            } else if (atStart) {
                out.append(upper1(c));
                atStart = false;
            } else {
                out.appendCodePoint(c);
            }
        }
        return nfc(out.toString());
    }

    private static boolean isMark(int c) {
        int t = Character.getType(c);
        return t == Character.NON_SPACING_MARK || t == Character.COMBINING_SPACING_MARK || t == Character.ENCLOSING_MARK;
    }

    private static String upper1(int c) {
        if (c == 'i') return "İ";
        if (c == 'ı') return "I";
        return new String(Character.toChars(c)).toUpperCase(Locale.ROOT);
    }

    public static String casefold(String s) {
        return fold(s, false);
    }

    /** Comparison key; identical to {@link #fold(String, boolean)} by spec 02 section 3.1. */
    public static String casefold(String s, boolean diacritics) {
        return fold(s, diacritics);
    }

    // ---------------------------------------------------------------- normalize (spec 02)

    private static final String ZERO_WIDTH = "​‌‍﻿⁠";
    private static final String DIRECTIONS = "‎‏‪‫‬‭‮⁦⁧⁨⁩";
    private static final String PUNCT_FROM = "’ʼ‘´`“”–—‒−";
    private static final String PUNCT_TO = "'''''\"\"----";
    private static final String SPACES = "            "
            + "   　\t\n\r\u000b\u000c";
    private static final String FOLD_FROM = "çğıöşüâîûéèñ";
    private static final String FOLD_TO = "cgiosuaiueen";

    public static String clean(String s) {
        return clean(s, CleanOptions.DEFAULT);
    }

    /** Strip invisible characters, unify punctuation and whitespace. */
    public static String clean(String s, CleanOptions o) {
        if (check(s, "clean").isEmpty()) return "";
        if (o == null) o = CleanOptions.DEFAULT;
        StringBuilder kept = new StringBuilder(s.length());
        for (int c : s.codePoints().toArray()) {
            if (o.directions() && DIRECTIONS.indexOf(c) >= 0) continue;
            if (ZERO_WIDTH.indexOf(c) >= 0 && !(o.keepZwnj() && c == 0x200c)) continue;
            if (c == 0x00ad) continue;
            kept.appendCodePoint(c);
        }
        s = kept.toString();
        // The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
        if (o.form() != null && !o.form().isEmpty()) s = Normalizer.normalize(s, Normalizer.Form.valueOf(o.form()));
        StringBuilder sb = new StringBuilder(s.length());
        for (int c : s.codePoints().toArray()) {
            int p = PUNCT_FROM.indexOf(c);
            if (p >= 0) sb.append(PUNCT_TO.charAt(p));
            else if (SPACES.indexOf(c) >= 0) sb.append(' ');
            else sb.appendCodePoint(c);
        }
        s = sb.toString();
        if (o.collapseSpaces()) s = String.join(" ", split(s));
        if (o.trim()) s = strip(s, TrKit::isSpace);
        return s;
    }

    public static String fold(String s) {
        return fold(s, false);
    }

    /** ASCII fold: {@code fold_map(lower(NFC(s)))}; {@code diacritics} also drops Latin combining marks. */
    public static String fold(String s, boolean diacritics) {
        s = lower(s);
        if (s.isEmpty()) return "";
        if (diacritics) s = filter(nfd(s), c -> c < 0x0300 || c >= 0x0370);
        // folding can expose a composable pair (û + U+0301, o + U+0308), so fold
        // again until nothing changes; a changing pass always composes, so it ends
        String out = foldPass(s);
        for (String again = foldPass(out); !again.equals(out); again = foldPass(out)) out = again;
        return out;
    }

    private static String foldPass(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int c : s.codePoints().toArray()) {
            int f = FOLD_FROM.indexOf(c);
            if (f >= 0) sb.append(FOLD_TO.charAt(f));
            else sb.appendCodePoint(c);
        }
        return nfc(sb.toString());
    }

    public static String slug(String s) {
        return slug(s, SlugOptions.DEFAULT);
    }

    /** URL/ID-safe key; apostrophes are dropped rather than turned into a separator. */
    public static String slug(String s, SlugOptions o) {
        if (o == null) o = SlugOptions.DEFAULT;
        String folded = fold(clean(s, o.clean()));
        if (folded.isEmpty()) return "";
        String sep = o.sep();
        String keep = o.keep();
        StringBuilder sb = new StringBuilder();
        String last = null;
        for (int c : folded.codePoints().toArray()) {
            boolean kept = keep.indexOf(c) >= 0;
            if (c == '\'' && !kept) continue;
            String piece = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || kept ? new String(Character.toChars(c)) : sep;
            if (piece.equals(sep) && sep.equals(last)) continue;
            sb.append(piece);
            last = piece;
        }
        IntPredicate inSep = c -> sep.indexOf(c) >= 0;
        String result = strip(sb.toString(), inSep);
        Integer maxLen = o.maxLen();
        if (maxLen != null && length(result) > maxLen) {
            int limit = result.offsetByCodePoints(0, maxLen);
            int cut = sep.length() > limit ? -1 : result.lastIndexOf(sep, limit - sep.length());
            result = strip(result.substring(0, cut > 0 ? cut : limit), inSep);
        }
        return length(result) >= o.minLen() ? result : "";
    }

    // spec 02 section 5; 'ç' is deliberately absent, it is a core Turkish letter.
    private static final String MOJI_SCORE_CHARS = "ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö";
    private static final Charset[] MOJI_ENCODINGS = {
        StandardCharsets.ISO_8859_1, Charset.forName("windows-1252"), Charset.forName("windows-1254"), Charset.forName("ISO-8859-9"),
    };

    /** Undo UTF-8 text decoded as latin-1/cp1252/cp1254/iso-8859-9; a change is kept only when the score drops. */
    public static String fixMojibake(String s) {
        if (check(s, "fixMojibake").isEmpty()) return "";
        // a changing pass always lowers the score, so it ends
        while (true) {
            String candidate = repairPass(s);
            if (candidate.equals(s)) return s;
            s = candidate;
        }
    }

    private static int mojiScore(String s) {
        return (int) s.codePoints().filter(c -> MOJI_SCORE_CHARS.indexOf(c) >= 0 || (c >= 0x80 && c <= 0x9f)).count();
    }

    private static byte[] encode(String s, Charset cs) {
        try {
            ByteBuffer bb = cs.newEncoder().encode(CharBuffer.wrap(s));
            byte[] out = new byte[bb.remaining()];
            bb.get(out);
            return out;
        } catch (CharacterCodingException e) {
            return null;
        }
    }

    private static boolean decodable(int c) {
        if (c < 0x80) return true;
        String one = new String(Character.toChars(c));
        for (Charset cs : MOJI_ENCODINGS) if (encode(one, cs) != null) return true;
        return false;
    }

    private static String repairSegment(String segment) {
        String best = segment;
        int bestScore = mojiScore(segment);
        for (Charset cs : MOJI_ENCODINGS) {
            byte[] raw = encode(segment, cs);
            if (raw == null) continue;
            String candidate;
            try {
                candidate = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(raw)).toString();
            } catch (CharacterCodingException e) {
                continue;
            }
            int score = mojiScore(candidate);
            if (score < bestScore) {
                best = candidate;
                bestScore = score;
            }
        }
        return best;
    }

    private static String repairPass(String s) {
        StringBuilder result = new StringBuilder();
        StringBuilder segment = new StringBuilder();
        for (int c : s.codePoints().toArray()) {
            if (decodable(c)) {
                segment.appendCodePoint(c);
                continue;
            }
            if (segment.length() > 0) {
                result.append(repairSegment(segment.toString()));
                segment.setLength(0);
            }
            result.appendCodePoint(c);
        }
        if (segment.length() > 0) result.append(repairSegment(segment.toString()));
        return result.toString();
    }

    public static String normalize(String s) {
        return normalize(s, NormalizeOptions.DEFAULT);
    }

    /** One-call pipeline: optional mojibake repair, clean, optional fold (spec 02 section 6). */
    public static String normalize(String s, NormalizeOptions o) {
        if (check(s, "normalize").isEmpty()) return "";
        if (o == null) o = NormalizeOptions.DEFAULT;
        if (o.mojibake()) s = fixMojibake(s);
        s = clean(s, o.clean());
        if (o.fold() || o.stripDiacritics()) s = fold(s, o.stripDiacritics());
        return s;
    }

    // ---------------------------------------------------------------- suffix (spec 03)

    /** {@code suffix("kitap", SuffixKind.ACC) -> "kitabı"}. */
    public static String suffix(String word, SuffixKind kind) {
        return Suffix.apply(word, kind, true);
    }

    /** {@code apostrophe=false} suppresses the apostrophe (URLs, labels, slugs). */
    public static String suffix(String word, SuffixKind kind, boolean apostrophe) {
        return Suffix.apply(word, kind, apostrophe);
    }

    /** {@code kind} accepts canonical names and the aliases of spec 03 section 2. */
    public static String suffix(String word, String kind) {
        return Suffix.apply(word, SuffixKind.parse(kind), true);
    }

    public static String suffix(String word, String kind, boolean apostrophe) {
        return Suffix.apply(word, SuffixKind.parse(kind), apostrophe);
    }

    // ---------------------------------------------------------------- numbers (spec 03 section 9)

    private static final String[] ONES = {"sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"};
    private static final String[] TENS = {"", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"};

    /** {@code numwords(45) -> "kırk beş"}; range -999999999..999999999. */
    public static String numwords(long n) {
        if (n > MAX_NUMBER || n < -MAX_NUMBER) {
            throw new IllegalArgumentException("numwords() supports 0.." + MAX_NUMBER + ", got " + n);
        }
        return n < 0 ? "eksi " + underMillion((int) -n) : underMillion((int) n);
    }

    /** Reads the whole part only: {@code 45.9 -> "kırk beş"}. */
    public static String numwords(double n) {
        if (Double.isNaN(n) || Double.isInfinite(n) || Math.abs(n) >= 1e18) {
            throw new IllegalArgumentException("numwords() supports 0.." + MAX_NUMBER + ", got " + n);
        }
        return numwords((long) n);
    }

    // No repeated groups: java.util.regex recurses per repetition and overflows on long input.
    private static final Pattern NUMERIC = Pattern.compile("[+-]?(?!.*[.,][.,])[0-9][0-9.,]*+(?<![.,])");
    private static final Pattern GROUPED = Pattern.compile("[+-]?[0-9]{1,3}(?:\\.[0-9]{3})++(?:,[0-9]++)?+");

    static boolean isNumber(String s) {
        return NUMERIC.matcher(s).matches();
    }

    /**
     * Reads the whole part of an ASCII numeric string ({@code "-45,5" -> "eksi kırk beş"});
     * dots between groups of three are thousands separators ({@code "1.000" -> "bin"}).
     */
    public static String numwords(String n) {
        String text = strip(check(n, "numwords"), TrKit::isSpace);
        if (!isNumber(text)) throw new IllegalArgumentException("numwords() cannot read '" + n + "' as a number");
        if (GROUPED.matcher(text).matches()) text = text.replace(".", "");
        int end = 0;
        while (end < text.length() && text.charAt(end) != '.' && text.charAt(end) != ',') end++;
        return numwords(new BigInteger(text.substring(0, end)));
    }

    private static String numwords(BigInteger n) {
        if (n.abs().compareTo(BigInteger.valueOf(MAX_NUMBER)) > 0) {
            throw new IllegalArgumentException("numwords() supports 0.." + MAX_NUMBER + ", got " + n);
        }
        return numwords(n.longValue());
    }

    private static String underMillion(int n) {
        int millions = n / 1_000_000, rest = n % 1_000_000;
        if (millions == 0) return underThousandScale(n);
        String head = numwords(millions) + " milyon";
        return rest != 0 ? head + " " + underThousandScale(rest) : head;
    }

    private static String underThousandScale(int n) {
        int thousands = n / 1000, rest = n % 1000;
        if (thousands == 0) return underThousand(n);
        String head = thousands == 1 ? "bin" : numwords(thousands) + " bin";
        return rest != 0 ? head + " " + underThousand(rest) : head;
    }

    private static String underThousand(int n) {
        int hundreds = n / 100, rest = n % 100;
        if (hundreds == 0) return underHundred(n);
        String head = hundreds == 1 ? "yüz" : ONES[hundreds] + " yüz";
        return rest != 0 ? head + " " + underHundred(rest) : head;
    }

    private static String underHundred(int n) {
        int tens = n / 10, ones = n % 10;
        if (tens == 0) return ONES[ones];
        if (ones == 0) return TENS[tens];
        return TENS[tens] + " " + ONES[ones];
    }

    // ---------------------------------------------------------------- search (spec 04)

    /** {@code fold(lower(NFC(t)))}: pure ASCII lowercase for Turkish input, apostrophes kept. */
    public static String searchKey(String token) {
        if (check(token, "searchKey").isEmpty()) return "";
        return fold(lower(nfc(token)));
    }

    /** First 5 code points of {@link #searchKey}; a cheap baseline, not a stemmer. */
    public static String stemF5(String token) {
        String key = searchKey(token);
        return length(key) <= 5 ? key : key.substring(0, key.offsetByCodePoints(0, 5));
    }

    /** One token of {@link #tokenize}; offsets count code points, kind is word, number or punct. */
    public record Token(String text, int start, int end, String kind) {
    }

    /** Word, number and punctuation tokens with code point offsets (spec 07). */
    public static List<Token> tokenize(String s) {
        int[] cps = check(s, "tokenize").codePoints().toArray();
        List<Token> out = new ArrayList<>();
        int n = cps.length;
        int i = 0;
        while (i < n) {
            int c = cps[i];
            if (isSpace(c) || Character.getType(c) == Character.FORMAT) {
                i++;
                continue;
            }
            if (!inRun(c)) {
                out.add(new Token(new String(cps, i, 1), i, i + 1, "punct"));
                i++;
                continue;
            }
            int j = i + 1;
            while (j < n) {
                c = cps[j];
                boolean hasNext = j + 1 < n;
                boolean numberSep = (c == '.' || c == ',') && isNd(cps[j - 1]) && hasNext && isNd(cps[j + 1]);
                boolean joiner = APOSTROPHES.indexOf(c) >= 0 && isLmn(cps[j - 1]) && hasNext && isLmn(cps[j + 1]);
                if (!(inRun(c) || numberSep || joiner)) break;
                j++;
            }
            while (Character.getType(cps[j - 1]) == Character.FORMAT) j--;
            int headEnd = j;
            for (int k = i; k < j; k++) {
                if (APOSTROPHES.indexOf(cps[k]) >= 0) {
                    headEnd = k;
                    break;
                }
            }
            String kind = "number";
            for (int k = i; k < headEnd; k++) {
                if (Character.isLetter(cps[k])) {
                    kind = "word";
                    break;
                }
            }
            out.add(new Token(new String(cps, i, j - i), i, j, kind));
            i = j;
        }
        return out;
    }

    /** Snowball Turkish stem (3.2.0) of one word after Turkish lowercasing (spec 08). */
    public static String stem(String word) {
        if (check(word, "stem").isEmpty()) return "";
        String low = lower(word);
        // The Snowball Java runtime counts UTF-16 units and libstemmer counts code points, so each
        // astral character stands in as an unused private-use BMP character while stemming.
        // shortcut: more than 6400 distinct astral characters in one word would run out of placeholders.
        Map<Integer, Character> placeholder = new java.util.HashMap<>();
        Map<Character, Integer> back = new java.util.HashMap<>();
        StringBuilder sb = new StringBuilder(low.length());
        char free = '';
        for (int c : low.codePoints().toArray()) {
            if (c < 0x10000) {
                sb.append((char) c);
                continue;
            }
            Character p = placeholder.get(c);
            if (p == null) {
                while (low.indexOf(free) >= 0) free++;
                p = free++;
                placeholder.put(c, p);
                back.put(p, c);
            }
            sb.append(p.charValue());
        }
        io.github.akiciemir.trkit.snowball.TurkishStemmer stemmer = new io.github.akiciemir.trkit.snowball.TurkishStemmer();
        stemmer.setCurrent(sb.toString());
        stemmer.stem();
        String stemmed = stemmer.getCurrent();
        if (back.isEmpty()) return stemmed;
        StringBuilder restored = new StringBuilder(stemmed.length());
        for (char ch : stemmed.toCharArray()) {
            Integer cp = back.get(ch);
            if (cp != null) restored.appendCodePoint(cp);
            else restored.append(ch);
        }
        return restored.toString();
    }

    /** Restores Turkish letters in ASCII-typed text (spec 09). */
    public static String deasciify(String s) {
        return Deasciify.deasciify(check(s, "deasciify"));
    }

    private static boolean isNd(int c) {
        return Character.getType(c) == Character.DECIMAL_DIGIT_NUMBER;
    }

    private static boolean isLmn(int c) {
        switch (Character.getType(c)) {
            case Character.UPPERCASE_LETTER, Character.LOWERCASE_LETTER, Character.TITLECASE_LETTER,
                    Character.MODIFIER_LETTER, Character.OTHER_LETTER, Character.NON_SPACING_MARK,
                    Character.ENCLOSING_MARK, Character.COMBINING_SPACING_MARK, Character.DECIMAL_DIGIT_NUMBER,
                    Character.LETTER_NUMBER, Character.OTHER_NUMBER:
                return true;
            default:
                return false;
        }
    }

    private static boolean inRun(int c) {
        return isLmn(c) || Character.getType(c) == Character.FORMAT;
    }

    /** {@code [[display, key, stem], ...]}; single-character tokens are dropped. */
    public static List<List<String>> searchTokens(String text) {
        List<List<String>> tokens = new ArrayList<>();
        if (check(text, "searchTokens").isEmpty()) return tokens;
        StringBuilder current = new StringBuilder();
        for (int c : nfc(text).codePoints().toArray()) {
            if (Character.isLetter(c) || isNumeric(c) || APOSTROPHES.indexOf(c) >= 0) {
                current.appendCodePoint(c);
            } else if (current.length() > 0) {
                emit(tokens, current.toString());
                current.setLength(0);
            }
        }
        if (current.length() > 0) emit(tokens, current.toString());
        return tokens;
    }

    private static void emit(List<List<String>> tokens, String raw) {
        String display = strip(raw, c -> APOSTROPHES.indexOf(c) >= 0);
        if (length(display) <= 1) return;
        String key = searchKey(display);
        tokens.add(List.of(display, key, stemF5(key)));
    }

    /** Settings ready to merge into a Meilisearch index (spec 04 section 5); a fresh mutable map each call. */
    public static Map<String, Object> meilisearchPreset() {
        Map<String, Object> synonyms = new LinkedHashMap<>();
        synonyms.put("tv", new ArrayList<>(List.of("televizyon")));
        synonyms.put("telefon", new ArrayList<>(List.of("cep", "gsm")));
        Map<String, Object> sizes = new LinkedHashMap<>();
        sizes.put("oneTypo", 5);
        sizes.put("twoTypos", 9);
        Map<String, Object> typo = new LinkedHashMap<>();
        typo.put("enabled", true);
        typo.put("minWordSizeForTypos", sizes);
        typo.put("disableOnWords", new ArrayList<>(List.of("türkiye", "istanbul")));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("stopWords", new ArrayList<>(stopwords()));
        out.put("synonyms", synonyms);
        out.put("typoTolerance", typo);
        out.put("separatorToIndex", new ArrayList<>(List.of("'", "-")));
        out.put("prefixSearch", "last");
        return out;
    }

    // ---------------------------------------------------------------- data (spec 05)

    /** Exception table: {@code words}, {@code softening_exempt}, {@code no_buffer}, ... (read-only). */
    public static Map<String, Object> exceptions() {
        return DataStore.exceptions();
    }

    /** Turkish letter names, e.g. {@code Ç -> çe} (read-only). */
    public static Map<String, String> letters() {
        return DataStore.letters();
    }

    /** Known abbreviation readings, e.g. {@code TBMM -> te be me me} (read-only). */
    public static Map<String, Object> abbreviations() {
        return DataStore.abbreviations();
    }

    /** Search stopwords, stored already folded to ASCII (read-only). */
    public static List<String> stopwords() {
        return DataStore.stopwords();
    }

    /** A mutable deep copy of the exception table with the caller's sections merged in. */
    @SuppressWarnings("unchecked")
    public static Map<String, Object> loadExceptions(Map<String, ?> overrides) {
        Map<String, Object> merged = (Map<String, Object>) Json.parse(Json.write(exceptions()));
        if (overrides == null) return merged;
        overrides.forEach((section, values) -> {
            Object current = merged.get(section);
            if (values instanceof Map && current instanceof Map) ((Map<String, Object>) current).putAll((Map<String, Object>) values);
            else merged.put(section, values);
        });
        return merged;
    }

    /** URL of the bundled data directory (a {@code file:} or {@code jar:} URL ending in {@code /}). */
    public static String dataPath() {
        return DataStore.location();
    }

    /** Parsed bundled {@code MANIFEST.json} (read-only). */
    public static Map<String, Object> dataManifest() {
        return DataStore.manifest();
    }

    // ---------------------------------------------------------------- helpers

    static String check(String s, String fn) {
        if (s == null) throw new IllegalArgumentException(fn + "() expects a string, got null");
        return s;
    }

    static int length(String s) {
        return s.codePointCount(0, s.length());
    }

    /** Python's str.isspace(). */
    static boolean isSpace(int c) {
        return (c >= 0x09 && c <= 0x0d) || (c >= 0x1c && c <= 0x20) || c == 0x85 || c == 0xa0 || c == 0x1680
                || (c >= 0x2000 && c <= 0x200a) || c == 0x2028 || c == 0x2029 || c == 0x202f || c == 0x205f || c == 0x3000;
    }

    // Numeric_Type=Digit ranges outside Nd: superscripts, circled digits, ...
    private static final int[] DIGIT_RANGES = {
        0xb2, 0xb3, 0xb9, 0xb9, 0x1369, 0x1371, 0x19da, 0x19da, 0x2070, 0x2070, 0x2074, 0x2079, 0x2080, 0x2089,
        0x2460, 0x2468, 0x2474, 0x247c, 0x2488, 0x2490, 0x24ea, 0x24ea, 0x24f5, 0x24fd, 0x24ff, 0x24ff, 0x2776, 0x277e,
        0x2780, 0x2788, 0x278a, 0x2792, 0x10a40, 0x10a43, 0x10e60, 0x10e68, 0x11052, 0x1105a, 0x1f100, 0x1f10a,
    };

    /** Python's str.isdigit() for one code point. */
    private static boolean isDigit(int c) {
        if (Character.isDigit(c)) return true;
        for (int i = 0; i < DIGIT_RANGES.length; i += 2) {
            if (c >= DIGIT_RANGES[i] && c <= DIGIT_RANGES[i + 1]) return true;
        }
        return false;
    }

    private static boolean isNumeric(int c) {
        int t = Character.getType(c);
        return t == Character.DECIMAL_DIGIT_NUMBER || t == Character.LETTER_NUMBER || t == Character.OTHER_NUMBER;
    }

    /** Python's str.split() with no argument. */
    static List<String> split(String s) {
        List<String> out = new ArrayList<>();
        StringBuilder cur = new StringBuilder();
        for (int c : s.codePoints().toArray()) {
            if (isSpace(c)) {
                if (cur.length() > 0) out.add(cur.toString());
                cur.setLength(0);
            } else {
                cur.appendCodePoint(c);
            }
        }
        if (cur.length() > 0) out.add(cur.toString());
        return out;
    }

    /** Strips code points matching {@code p} from both ends, like Python's str.strip(chars). */
    static String strip(String s, IntPredicate p) {
        int start = 0, end = s.length();
        while (start < end && p.test(s.codePointAt(start))) start += Character.charCount(s.codePointAt(start));
        while (end > start && p.test(s.codePointBefore(end))) end -= Character.charCount(s.codePointBefore(end));
        return s.substring(start, end);
    }

    private static String filter(String s, IntPredicate keep) {
        StringBuilder sb = new StringBuilder(s.length());
        s.codePoints().filter(keep).forEach(sb::appendCodePoint);
        return sb.toString();
    }
}
