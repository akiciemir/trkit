# frozen_string_literal: true

module TrKit
  # Turkish noun suffixes (spec 03): plural, genitive and the cases.
  # Rules first; data/exceptions.toml wins over them.
  module Suffix
    # spec 03 section 2: canonical kind => aliases
    KINDS = {
      "nom" => %w[nominal isim],
      "gen" => %w[genitive ilgi genel],
      "dat" => %w[dative yönelme hedef],
      "abl" => %w[ablative ayrilma çıkma],
      "loc" => %w[locative bulunma],
      "eq" => %w[equative esitlik],
      "ins" => %w[instrumental arac],
      "acc" => %w[accusative belirtme],
      "poss" => %w[possessive iyelik],
      "plur" => %w[plural cogul çoğul],
      "dim" => []
    }.transform_values(&:freeze).freeze

    # spec 03 section 4
    FRONT_VOWELS = %w[e i ö ü î].freeze
    TURKISH_VOWELS = %w[a e ı i o ö u ü â î û].freeze

    # The I of -(n)In and -I follows the last vowel with a/e raised to ı/i.
    I_BY_VOWEL = {
      "a" => "ı", "e" => "i", "ı" => "ı", "i" => "i",
      "o" => "u", "u" => "u", "ö" => "ü", "ü" => "ü",
      "â" => "ı", "î" => "i", "û" => "u"
    }.freeze

    # spec 03 section 6
    SOFTENING = { "p" => "b", "ç" => "c", "k" => "ğ" }.freeze
    # spec 03 section 7
    HARD_CONSONANTS = %w[f s t k ç ş h p].freeze
    BUFFERS = { "gen" => "n", "dat" => "y", "acc" => "y", "poss" => "s" }.freeze

    NUMBER_RE = /\A[+-]?[0-9]+(?:[.,][0-9]+)*/

    module_function

    # Canonical kind name; unknown names raise in every port.
    def canonical_kind(kind)
      kind = kind.to_s
      KINDS.each do |canonical, aliases|
        return canonical if kind == canonical || aliases.include?(kind)
      end
      raise ArgumentError, "unknown suffix kind '#{kind}'; expected one of #{KINDS.keys.sort.join(", ")}"
    end

    # add("kitap", "acc") == "kitabı"; apostrophe: false drops the apostrophe on proper nouns.
    def add(word, kind, apostrophe: true)
      kind = canonical_kind(kind)
      word = Unicode.strip(Unicode.check(word, "suffix"))
      return "" if word.empty?

      table = Data.exceptions

      # 1. repair (spec 03 section 11)
      word = (table["repair"] || {}).fetch(word, word).to_s
      return "" if word.empty?

      original = word
      base = Text.lower(word)
      return "" if base.empty?

      # 2. numbers (spec 03 section 9)
      m = NUMBER_RE.match(base)
      if m
        has_tail = word.length > m[0].length
        return number_path(original, m[0], has_tail, kind, apostrophe, table)
      end

      # 3. acronyms and abbreviations (spec 03 section 10)
      reading = reading(original)
      return acronym_path(original, reading[0], kind, apostrophe, table, reading[1]) if reading

      # 4. the exception table wins over every rule (spec 05 section 3.1)
      kind = table_kind(kind, base)
      entry = inner_caps?(original) ? nil : exception_entry(table, base)
      return restore_case(entry[kind].to_s, original) if entry.is_a?(Hash) && entry.key?(kind)

      restore_case(rule(base, original, kind, apostrophe, table), original)
    end

    # poss equals acc after a consonant, so the exception table keeps one form
    def table_kind(kind, base)
      kind == "poss" && !TURKISH_VOWELS.include?(base[-1]) ? "acc" : kind
    end

    def exception_entry(table, base)
      (table["words"] || {})[base]
    end

    # reading: the root is a number or acronym reading, which never softens.
    def rule(base, original, kind, apostrophe, table, reading: false)
      chars = base.chars
      vowel = chars.reverse_each.find { |c| TURKISH_VOWELS.include?(c) }
      return base if vowel.nil? || kind == "nom"

      front = FRONT_VOWELS.include?(vowel)
      a = front ? "e" : "a"
      last = chars.last
      ends_vowel = TURKISH_VOWELS.include?(last)
      proper = starts_upper?(original)
      inner_caps = inner_caps?(original)
      # spec 03 section 8: proper nouns take the apostrophe on every case suffix
      mark = apostrophe && proper ? "'" : ""

      case kind
      when "dim"
        # spec 03 P2: poss comes from the exception table when the word has one
        poss_kind = table_kind("poss", base)
        entry = inner_caps || reading ? nil : exception_entry(table, base)
        poss = if entry.is_a?(Hash) && entry.key?(poss_kind)
                 entry[poss_kind].to_s
               else
                 rule(base, original, poss_kind, apostrophe, table, reading: reading)
               end
        return rule(poss, original, "plur", apostrophe, table, reading: reading)
      when "plur"
        doubled = inner_caps ? "" : (table["double_final"] || {})[base].to_s
        return doubled unless doubled.empty?

        # Türk -> Türkler, but TÜİK -> TÜİK'ler
        return "#{base}#{inner_caps && !base.include?("'") ? mark : ""}l#{a}r"
      when "eq", "ins"
        return "#{base}#{mark}#{ends_vowel ? "y" : ""}l#{a}"
      when "abl", "loc"
        d = HARD_CONSONANTS.include?(last) ? "t" : "d"
        return "#{base}#{mark}#{d}#{a}#{kind == "abl" ? "n" : ""}"
      end

      # gen / dat / acc / poss: the buffer only appears after a vowel-final root (spec 03 section 5)
      buffer = ends_vowel ? BUFFERS[kind] : ""
      exempt = proper || reading || ((table["softening_exempt"] || {})[base] || []).include?(kind)
      stem = ends_vowel || exempt ? base : soften(base)
      i = I_BY_VOWEL[vowel]

      case kind
      when "gen" then "#{stem}#{mark}#{buffer}#{i}n"
      when "dat" then "#{stem}#{mark}#{buffer}#{a}"
      else "#{stem}#{mark}#{buffer}#{i}"
      end
    end

    # spec 03 section 6: one-syllable roots keep the consonant (üç -> üçün)
    def soften(base)
      last = base[-1]
      return base unless SOFTENING.key?(last) && base.each_char.count { |c| TURKISH_VOWELS.include?(c) } >= 2

      base[0...-1] + (base.end_with?("nk") ? "g" : SOFTENING[last])
    end

    # An uppercase letter after the first one: McDonald, İSTANBUL.
    def inner_caps?(word)
      tail = Unicode.nfc(word)[1..].to_s
      Text.lower(tail) != tail
    end

    def number_path(original, core, has_tail, kind, apostrophe, table)
      return original if has_tail # "6." keeps its punctuation, no suffix

      added = added(Numbers.numwords(core).split.last, kind, apostrophe, table)
      "#{core}#{apostrophe && !added.empty? ? "'" : ""}#{added}"
    end

    # The reading whose last word drives vowel harmony, plus an optional explicit suffix.
    def reading(word)
      bare = Unicode.nfc(word).gsub(/\P{L}+/, "")
      abbr = Data.abbreviations
      known = abbr[bare]
      known = abbr[word] if known.nil? || known == "" || known == {}
      override = nil
      if known.is_a?(Hash)
        override = known["suffix"]
        known = known["reading"]
      end
      return [known.to_s, override.nil? || override == "" ? nil : override.to_s] unless known.nil? || known == ""

      if bare.match?(/\A[A-Z]{2,}\z/)
        last = Data.letters.fetch(bare[-1], "")
        return [last, nil] unless last.empty?
      end
      nil
    end

    def acronym_path(original, reading, kind, apostrophe, table, override)
      if override
        added = override
      else
        last = reading.split(" ", -1).last.to_s
        return original if last.empty?

        added = added(last, kind, apostrophe, table)
      end
      "#{original}#{apostrophe && !added.empty? ? "'" : ""}#{added}"
    end

    # The part the suffix adds to last.
    def added(last, kind, apostrophe, table)
      rule(last, last, kind, apostrophe, table, reading: true)[last.length..].to_s
    end

    # Re-apply the input's capitalisation: "Ankara" -> "Ankara'dan", "McDonald" -> "McDonald'ın".
    def restore_case(form, original)
      source = Unicode.nfc(original)
      base = Text.lower(original)
      if inner_caps?(original) && source.length == base.length
        kept = 0
        kept += 1 while kept < form.length && kept < base.length && form[kept] == base[kept]
        return source[0, kept] + form[kept..]
      end
      return form if form.empty? || !starts_upper?(original)

      Text.upper(form[0]) + form[1..]
    end

    def starts_upper?(s)
      !s.empty? && Unicode.upper?(s[0])
    end

    private_class_method :table_kind, :exception_entry, :rule, :soften, :inner_caps?, :number_path, :reading, :acronym_path,
                         :added, :restore_case, :starts_upper?
  end
end
