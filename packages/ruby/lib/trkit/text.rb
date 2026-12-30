# frozen_string_literal: true

module TrKit
  # Turkish-aware casing (spec 01), normalisation (spec 02), search keys (spec 04),
  # tokens (spec 07) and stems (spec 08).
  #
  # Every function takes and returns UTF-8 strings and returns "" for "".
  # @api private
  module Text
    # spec 01 section 2.6: the apostrophes title() collapses to U+0027
    APOSTROPHES = ["'", "’", "ʼ", "‘", "´", "`"].freeze

    DOT_ABOVE = "̇"

    # spec 02 section 2.1
    ZERO_WIDTH = "​‌‍﻿⁠"
    DIRECTIONS = "‎‏‪-‮⁦-⁩"
    SOFT_HYPHEN = "­"

    # spec 02 section 2.3
    PUNCT_MAP = {
      "’" => "'", "ʼ" => "'", "‘" => "'", "´" => "'", "`" => "'",
      "“" => '"', "”" => '"',
      "–" => "-", "—" => "-", "‒" => "-", "−" => "-"
    }.freeze
    PUNCT_RE = Regexp.union(PUNCT_MAP.keys)

    # spec 02 section 2.2
    SPACES_RE = /[   -   　\t\n\r\v\f]/

    # spec 02 section 3
    FOLD_MAP = {
      "ç" => "c", "ğ" => "g", "ı" => "i", "ö" => "o", "ş" => "s", "ü" => "u",
      "â" => "a", "î" => "i", "û" => "u", "é" => "e", "è" => "e", "ñ" => "n"
    }.freeze
    FOLD_RE = Regexp.union(FOLD_MAP.keys)

    # spec 02 section 5: U+0080..U+009F count too
    MOJI_SCORE = [
      0xC2, 0xC3, 0xC4, 0xC5, 0xE0, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xE8, 0xE9, 0xEA,
      0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xF0, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5, 0xF6
    ].freeze
    MOJI_ENCODINGS = %w[latin-1 cp1252 cp1254 iso-8859-9].freeze

    # Code point => byte for the windows-125x 0x80..0x9F block.
    CP1252_HIGH = {
      0x152 => 0x8C, 0x153 => 0x9C, 0x160 => 0x8A, 0x161 => 0x9A, 0x178 => 0x9F, 0x17D => 0x8E,
      0x17E => 0x9E, 0x192 => 0x83, 0x2C6 => 0x88, 0x2DC => 0x98, 0x2013 => 0x96, 0x2014 => 0x97,
      0x2018 => 0x91, 0x2019 => 0x92, 0x201A => 0x82, 0x201C => 0x93, 0x201D => 0x94, 0x201E => 0x84,
      0x2020 => 0x86, 0x2021 => 0x87, 0x2022 => 0x95, 0x2026 => 0x85, 0x2030 => 0x89, 0x2039 => 0x8B,
      0x203A => 0x9B, 0x20AC => 0x80, 0x2122 => 0x99
    }.freeze
    # Turkish letters that cp1254 and ISO-8859-9 put where Latin-1 has Ð Ý Þ ð ý þ.
    TURKISH_BYTES = { 0x11E => 0xD0, 0x11F => 0xF0, 0x130 => 0xDD, 0x131 => 0xFD, 0x15E => 0xDE, 0x15F => 0xFE }.freeze

    CASE_IGNORABLE = /\A[\p{Mn}\p{Me}\p{Cf}\p{Lm}\p{Sk}'.:··՟״‘’․‧︓﹒﹕＇．：]\z/
    CASED = /\A[\p{Ll}\p{Lu}\p{Lt}ªºʰ-ʸˀ-ˁˠ-ˤͅͺჼᴬ-ᵪᵸᶛ-ᶿⁱⁿₐ-ₜⅠ-ⅿⒶ-ⓩⱼ-ⱽꚜ-ꚝꝰꟲ-ꟴꟸ-ꟹꭜ-ꭟꭩ\u{10780}\u{10783}-\u{10785}\u{10787}-\u{107B0}\u{107B2}-\u{107BA}\u{1E030}-\u{1E06D}\u{1F130}-\u{1F149}\u{1F150}-\u{1F169}\u{1F170}-\u{1F189}]\z/

    # Python str.upper() mappings that expand to more than one code point (SpecialCasing.txt).
    SPECIAL_UPPER = {
      0xDF => [0x53, 0x53], 0x149 => [0x2BC, 0x4E], 0x1F0 => [0x4A, 0x30C], 0x390 => [0x399, 0x308, 0x301],
      0x3B0 => [0x3A5, 0x308, 0x301], 0x587 => [0x535, 0x552], 0x1E96 => [0x48, 0x331], 0x1E97 => [0x54, 0x308],
      0x1E98 => [0x57, 0x30A], 0x1E99 => [0x59, 0x30A], 0x1E9A => [0x41, 0x2BE], 0x1F50 => [0x3A5, 0x313],
      0x1F52 => [0x3A5, 0x313, 0x300], 0x1F54 => [0x3A5, 0x313, 0x301], 0x1F56 => [0x3A5, 0x313, 0x342],
      0x1F80 => [0x1F08, 0x399], 0x1F81 => [0x1F09, 0x399], 0x1F82 => [0x1F0A, 0x399], 0x1F83 => [0x1F0B, 0x399],
      0x1F84 => [0x1F0C, 0x399], 0x1F85 => [0x1F0D, 0x399], 0x1F86 => [0x1F0E, 0x399], 0x1F87 => [0x1F0F, 0x399],
      0x1F88 => [0x1F08, 0x399], 0x1F89 => [0x1F09, 0x399], 0x1F8A => [0x1F0A, 0x399], 0x1F8B => [0x1F0B, 0x399],
      0x1F8C => [0x1F0C, 0x399], 0x1F8D => [0x1F0D, 0x399], 0x1F8E => [0x1F0E, 0x399], 0x1F8F => [0x1F0F, 0x399],
      0x1F90 => [0x1F28, 0x399], 0x1F91 => [0x1F29, 0x399], 0x1F92 => [0x1F2A, 0x399], 0x1F93 => [0x1F2B, 0x399],
      0x1F94 => [0x1F2C, 0x399], 0x1F95 => [0x1F2D, 0x399], 0x1F96 => [0x1F2E, 0x399], 0x1F97 => [0x1F2F, 0x399],
      0x1F98 => [0x1F28, 0x399], 0x1F99 => [0x1F29, 0x399], 0x1F9A => [0x1F2A, 0x399], 0x1F9B => [0x1F2B, 0x399],
      0x1F9C => [0x1F2C, 0x399], 0x1F9D => [0x1F2D, 0x399], 0x1F9E => [0x1F2E, 0x399], 0x1F9F => [0x1F2F, 0x399],
      0x1FA0 => [0x1F68, 0x399], 0x1FA1 => [0x1F69, 0x399], 0x1FA2 => [0x1F6A, 0x399], 0x1FA3 => [0x1F6B, 0x399],
      0x1FA4 => [0x1F6C, 0x399], 0x1FA5 => [0x1F6D, 0x399], 0x1FA6 => [0x1F6E, 0x399], 0x1FA7 => [0x1F6F, 0x399],
      0x1FA8 => [0x1F68, 0x399], 0x1FA9 => [0x1F69, 0x399], 0x1FAA => [0x1F6A, 0x399], 0x1FAB => [0x1F6B, 0x399],
      0x1FAC => [0x1F6C, 0x399], 0x1FAD => [0x1F6D, 0x399], 0x1FAE => [0x1F6E, 0x399], 0x1FAF => [0x1F6F, 0x399],
      0x1FB2 => [0x1FBA, 0x399], 0x1FB3 => [0x391, 0x399], 0x1FB4 => [0x386, 0x399], 0x1FB6 => [0x391, 0x342],
      0x1FB7 => [0x391, 0x342, 0x399], 0x1FBC => [0x391, 0x399], 0x1FC2 => [0x1FCA, 0x399], 0x1FC3 => [0x397, 0x399],
      0x1FC4 => [0x389, 0x399], 0x1FC6 => [0x397, 0x342], 0x1FC7 => [0x397, 0x342, 0x399], 0x1FCC => [0x397, 0x399],
      0x1FD2 => [0x399, 0x308, 0x300], 0x1FD3 => [0x399, 0x308, 0x301], 0x1FD6 => [0x399, 0x342],
      0x1FD7 => [0x399, 0x308, 0x342], 0x1FE2 => [0x3A5, 0x308, 0x300], 0x1FE3 => [0x3A5, 0x308, 0x301],
      0x1FE4 => [0x3A1, 0x313], 0x1FE6 => [0x3A5, 0x342], 0x1FE7 => [0x3A5, 0x308, 0x342], 0x1FF2 => [0x1FFA, 0x399],
      0x1FF3 => [0x3A9, 0x399], 0x1FF4 => [0x38F, 0x399], 0x1FF6 => [0x3A9, 0x342], 0x1FF7 => [0x3A9, 0x342, 0x399],
      0x1FFC => [0x3A9, 0x399], 0xFB00 => [0x46, 0x46], 0xFB01 => [0x46, 0x49], 0xFB02 => [0x46, 0x4C],
      0xFB03 => [0x46, 0x46, 0x49], 0xFB04 => [0x46, 0x46, 0x4C], 0xFB05 => [0x53, 0x54], 0xFB06 => [0x53, 0x54],
      0xFB13 => [0x544, 0x546], 0xFB14 => [0x544, 0x535], 0xFB15 => [0x544, 0x53B], 0xFB16 => [0x54E, 0x546],
      0xFB17 => [0x544, 0x53D]
    }.freeze

    # spec 04 section 5
    MEILISEARCH_SYNONYMS = { "tv" => ["televizyon"], "telefon" => %w[cep gsm] }.freeze
    MEILISEARCH_TYPO_DISABLED = %w[türkiye istanbul].freeze

    MARK_RE = /\A\p{M}\z/
    LETTER_ANY_RE = /\p{L}/
    FORMAT_RE = /\A\p{Cf}\z/
    ND_RE = /\A\p{Nd}\z/
    LMN_RE = /\A[\p{L}\p{M}\p{N}]\z/
    RUN_RE = /\A[\p{L}\p{M}\p{N}\p{Cf}]\z/
    LATIN_MARKS_RE = /[̀-ͯ]/

    module_function

    # --- case (spec 01) ------------------------------------------------------

    # I -> ı, İ -> i, everything else -> standard lowercase.
    def lower(s)
      s = Unicode.check(s, "lower")
      return "" if s.empty?

      s = nfc_tr(s).tr("Iİ", "ıi")
      # dropping U+0307 can expose a composable pair (spec 01 section 2.7)
      Unicode.nfc(lower_std(s).delete(DOT_ABOVE))
    end

    # i -> İ, ı -> I, everything else -> standard uppercase.
    def upper(s)
      s = Unicode.check(s, "upper")
      return "" if s.empty?

      # spec 01 P4 holds by construction: upper works on lower's output
      s = lower(s).tr("iı", "İI")
      Unicode.nfc(upper_std(s).delete(DOT_ABOVE))
    end

    # Title case that does not uppercase after an apostrophe or a digit.
    def title(s)
      s = Unicode.check(s, "title")
      return "" if s.empty?

      out = +""
      at_start = true
      nfc_tr(s).each_char do |c|
        if APOSTROPHES.include?(c)
          out << "'"
          at_start = false
        elsif c == DOT_ABOVE
          next
        elsif MARK_RE.match?(c)
          out << c # a combining mark belongs to the letter before it
        elsif !Unicode.letter?(c)
          out << c
          at_start = !Unicode.digit?(c)
        elsif at_start
          out << case c
                 when "i" then "İ"
                 when "ı" then "I"
                 else upper_std(c)
                 end
          at_start = false
        else
          out << c
        end
      end
      Unicode.nfc(out)
    end

    # Comparison key; identical to fold() (spec 02 section 3.1).
    def casefold(s, diacritics: false)
      fold(s, diacritics: diacritics)
    end

    # --- normalize (spec 02) ---------------------------------------------------

    def nfc(s) = Unicode.nfc(Unicode.check(s, "nfc"))

    def nfd(s) = Unicode.nfd(Unicode.check(s, "nfd"))

    # Strip invisible characters, unify punctuation, normalise whitespace.
    def clean(s, form: "NFC", collapse_spaces: true, trim: true, directions: false, keep_zwnj: false)
      s = Unicode.check(s, "clean")
      return "" if s.empty?

      s = s.delete(DIRECTIONS) if directions
      s = s.delete(keep_zwnj ? ZERO_WIDTH.delete("‌") : ZERO_WIDTH)
      s = s.delete(SOFT_HYPHEN)
      # The form step runs after removals so a removed character cannot leave a composable pair (spec 02 P1).
      s = Unicode.normalize_form(s, form).gsub(PUNCT_RE, PUNCT_MAP)
      s = s.gsub(SPACES_RE, " ")
      s = s.split(/#{Unicode::SPACE_CLASS}+/o).reject(&:empty?).join(" ") if collapse_spaces
      s = Unicode.strip(s) if trim
      s
    end

    # Fold to ASCII: fold_map(lower(NFC(s))); diacritics also drops Latin combining marks.
    def fold(s, diacritics: false)
      s = lower(s)
      return "" if s.empty?

      s = Unicode.nfd(s).gsub(LATIN_MARKS_RE, "") if diacritics
      # folding can expose a composable pair (û + U+0301, o + U+0308), so fold
      # again until nothing changes; a changing pass always composes, so it ends
      out = Unicode.nfc(s.gsub(FOLD_RE, FOLD_MAP))
      loop do
        again = Unicode.nfc(out.gsub(FOLD_RE, FOLD_MAP))
        return out if again == out

        out = again
      end
    end

    # URL/ID safe key. Apostrophes are dropped, not turned into a separator.
    def slug(s, sep: "-", keep: "", max_len: nil, min_len: 1, form: "NFC", collapse_spaces: true,
             trim: true, directions: false, keep_zwnj: false)
      sep = Unicode.check(sep, "slug")
      keep = Unicode.check(keep, "slug")
      s = fold(clean(s, form: form, collapse_spaces: collapse_spaces, trim: trim, directions: directions,
                        keep_zwnj: keep_zwnj))
      return "" if s.empty?

      keep_set = keep.chars
      collapsed = []
      s.each_char do |c|
        next if c == "'" && !keep_set.include?(c)

        c = sep unless c.match?(/\A[a-z0-9]\z/) || keep_set.include?(c)
        next if c == sep && collapsed.last == sep

        collapsed << c
      end
      result = strip_chars(collapsed.join, sep)

      if !max_len.nil? && result.length > max_len
        prefix = result[0...max_len].to_s # negative max_len slices like the reference
        cut = sep.empty? ? nil : prefix.rindex(sep)
        result = strip_chars(cut&.positive? ? prefix[0, cut] : prefix, sep)
      end
      result.length >= min_len ? result : ""
    end

    # Undo UTF-8 text decoded as latin-1/cp1252/cp1254/iso-8859-9; changes only when the score drops.
    def fix_mojibake(s)
      s = Unicode.check(s, "fix_mojibake")
      return "" if s.empty?

      # a changing pass always lowers the score, so it ends
      loop do
        candidate = repair_pass(s)
        return s if candidate == s

        s = candidate
      end
    end

    # One-call pipeline (spec 02 section 6).
    def normalize(s, form: "NFC", mojibake: false, collapse_spaces: true, trim: true, fold: false,
                  strip_diacritics: false, directions: false, keep_zwnj: false)
      s = Unicode.check(s, "normalize")
      return "" if s.empty?

      s = fix_mojibake(s) if mojibake
      s = clean(s, form: form, collapse_spaces: collapse_spaces, trim: trim, directions: directions,
                   keep_zwnj: keep_zwnj)
      s = Text.fold(s, diacritics: strip_diacritics) if fold || strip_diacritics
      s
    end

    # --- search (spec 04) ------------------------------------------------------

    # search_key(t) = fold(lower(NFC(t))): ASCII lowercase, apostrophes kept.
    def search_key(token)
      token = Unicode.check(token, "search_key")
      return "" if token.empty?

      fold(lower(Unicode.nfc(token)))
    end

    # First 5 characters of search_key(): a cheap baseline, not a stemmer.
    def stem_f5(token)
      search_key(token)[0, 5]
    end

    # [display, key, stem] per token; tokens of one character are dropped.
    def search_tokens(text)
      text = Unicode.check(text, "search_tokens")
      tokens = []
      current = +""
      Unicode.nfc(text).each_char do |ch|
        if Unicode.alnum?(ch) || APOSTROPHES.include?(ch)
          current << ch
        else
          emit(tokens, current)
          current = +""
        end
      end
      emit(tokens, current)
      tokens
    end

    # Word, number and punctuation tokens with code point offsets (spec 07).
    def tokenize(s)
      s = Unicode.check(s, "tokenize")
      chars = s.chars
      n = chars.length
      out = []
      i = 0
      while i < n
        c = chars[i]
        if Unicode.space?(c) || FORMAT_RE.match?(c)
          i += 1
          next
        end
        unless RUN_RE.match?(c)
          out << [c, i, i + 1, "punct"]
          i += 1
          next
        end
        j = i + 1
        while j < n
          c = chars[j]
          prev = chars[j - 1]
          nxt = chars[j + 1]
          number_sep = [".", ","].include?(c) && ND_RE.match?(prev) && !nxt.nil? && ND_RE.match?(nxt)
          joiner = APOSTROPHES.include?(c) && LMN_RE.match?(prev) && !nxt.nil? && LMN_RE.match?(nxt)
          break unless RUN_RE.match?(c) || number_sep || joiner

          j += 1
        end
        j -= 1 while FORMAT_RE.match?(chars[j - 1])
        run = chars[i...j]
        cut = run.index { |ch| APOSTROPHES.include?(ch) }
        head = cut.nil? ? run : run[0, cut]
        kind = head.any? { |ch| LETTER_ANY_RE.match?(ch) } ? "word" : "number"
        out << [run.join, i, j, kind]
        i = j
      end
      out
    end

    # Snowball Turkish stem (3.2.0) of one word after Turkish lowercasing (spec 08).
    def stem(word)
      word = Unicode.check(word, "stem")
      return "" if word.empty?

      Snowball::TurkishStemmer.new.stem(lower(word))
    end

    # Settings ready to merge into a Meilisearch index.
    def meilisearch_preset
      {
        "stopWords" => Data.stopwords.dup,
        "synonyms" => MEILISEARCH_SYNONYMS.transform_values(&:dup),
        "typoTolerance" => {
          "enabled" => true,
          "minWordSizeForTypos" => { "oneTypo" => 5, "twoTypos" => 9 },
          "disableOnWords" => MEILISEARCH_TYPO_DISABLED.dup
        },
        "separatorToIndex" => ["'", "-"],
        "prefixSearch" => "last"
      }
    end

    # --- internals -------------------------------------------------------------

    # NFC plus i + U+0307 -> İ, which NFC skips (U+0130 is a composition exclusion).
    def nfc_tr(s)
      Unicode.nfc(s).gsub("i#{DOT_ABOVE}", "İ")
    end

    # Python str.lower(): simple mappings plus the Greek final sigma rule.
    def lower_std(s)
      return s.tr("A-Z", "a-z") if s.ascii_only?

      chars = s.chars
      out = +""
      chars.each_with_index do |c, i|
        cp = c.ord
        out << if cp == 0x3A3
                 final_sigma?(chars, i) ? "ς" : "σ"
               else
                 Unicode.lower_cp(cp)
               end
      end
      out
    end

    # Python str.upper(): simple mappings plus the unconditional SpecialCasing expansions.
    def upper_std(s)
      return s.tr("a-z", "A-Z") if s.ascii_only?

      out = []
      s.each_codepoint do |cp|
        special = SPECIAL_UPPER[cp]
        special ? out.concat(special) : out << Unicode.upper_cp(cp)
      end
      out.pack("U*")
    end

    def final_sigma?(chars, i)
      j = i - 1
      j -= 1 while j >= 0 && CASE_IGNORABLE.match?(chars[j])
      return false if j.negative? || !CASED.match?(chars[j])

      j = i + 1
      j += 1 while j < chars.length && CASE_IGNORABLE.match?(chars[j])
      j == chars.length || !CASED.match?(chars[j])
    end

    # Python str.strip(chars): drop any code point of set from both ends.
    def strip_chars(s, set)
      return s if set.empty? || s.empty?

      drop = set.chars
      chars = s.chars
      chars.shift while !chars.empty? && drop.include?(chars.first)
      chars.pop while !chars.empty? && drop.include?(chars.last)
      chars.join
    end

    def emit(tokens, current)
      chars = current.chars
      chars.shift while !chars.empty? && APOSTROPHES.include?(chars.first)
      chars.pop while !chars.empty? && APOSTROPHES.include?(chars.last)
      return if chars.length <= 1

      display = chars.join
      key = search_key(display)
      tokens << [display, key, stem_f5(key)]
    end

    # encoding => { code point => byte } for code points >= 0x80
    def encoders
      @encoders ||= begin
        latin1 = (0x80..0xFF).to_h { |b| [b, b] }
        high = (0xA0..0xFF).to_h { |b| [b, b] }
        turkish_bytes = TURKISH_BYTES.values
        turkish_high = high.reject { |cp, _| turkish_bytes.include?(cp) }.merge(TURKISH_BYTES)
        {
          "latin-1" => latin1,
          "cp1252" => high.merge(CP1252_HIGH),
          "cp1254" => turkish_high.merge(CP1252_HIGH.except(0x17D, 0x17E)),
          "iso-8859-9" => latin1.reject { |cp, _| turkish_bytes.include?(cp) }.merge(TURKISH_BYTES)
        }.freeze
      end
    end

    def moji_score(cps)
      cps.count { |cp| (cp >= 0x80 && cp <= 0x9F) || MOJI_SCORE.include?(cp) }
    end

    def decodable?(cp)
      cp < 0x80 || encoders.each_value.any? { |table| table.key?(cp) }
    end

    def repair_segment(segment)
      best = segment.pack("U*")
      best_score = moji_score(segment)
      MOJI_ENCODINGS.each do |encoding|
        table = encoders[encoding]
        bytes = segment.map { |cp| cp < 0x80 ? cp : table[cp] }
        next if bytes.include?(nil)

        raw = bytes.pack("C*").force_encoding(Encoding::UTF_8)
        next unless raw.valid_encoding?

        score = moji_score(raw.codepoints)
        if score < best_score
          best = raw
          best_score = score
        end
      end
      best
    end

    def repair_pass(s)
      result = +""
      segment = []
      s.each_codepoint do |cp|
        if decodable?(cp)
          segment << cp
          next
        end
        unless segment.empty?
          result << repair_segment(segment)
          segment = []
        end
        result << cp
      end
      result << repair_segment(segment) unless segment.empty?
      result
    end

    private_class_method :nfc_tr, :lower_std, :upper_std, :final_sigma?, :strip_chars, :emit, :encoders,
                         :moji_score, :decodable?, :repair_segment, :repair_pass
  end
end
