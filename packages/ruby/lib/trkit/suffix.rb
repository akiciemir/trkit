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
      "acc" => %w[accusative belirtme iyelik],
      "plur" => %w[plural cogul çoğul],
      "dim" => []
    }.freeze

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
    BUFFERS = { "gen" => "n", "dat" => "y", "acc" => "s" }.freeze

    NUMBER_RE = /\A[+-]?\p{Nd}+(?:[.,]\p{Nd}+)*/
    ND_RE = /\A\p{Nd}\z/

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
      entry = exception_entry(table, base)
      return restore_case(entry[kind].to_s, original) if entry.is_a?(Hash) && entry.key?(kind)

      restore_case(rule(base, original, kind, apostrophe, table), original)
    end

    def exception_entry(table, base)
      words = table["words"] || {}
      words[base] || words[Text.fold(base)]
    end

    def rule(base, original, kind, apostrophe, table)
      chars = base.chars
      vowel = chars.reverse_each.find { |c| TURKISH_VOWELS.include?(c) }
      return base if vowel.nil?

      front = FRONT_VOWELS.include?(vowel)
      a = front ? "e" : "a"
      last = chars.last
      ends_vowel = TURKISH_VOWELS.include?(last)
      # spec 03 section 5.1: a final ö/ü swallows the buffer
      absorb = %w[ö ü].include?(vowel)
      # spec 03 section 8: proper nouns take the apostrophe on every suffix
      mark = apostrophe && starts_upper?(original) ? "'" : ""

      case kind
      when "dim"
        # spec 03 P2: acc comes from the exception table when the word has one
        entry = exception_entry(table, base)
        acc = entry.is_a?(Hash) && entry.key?("acc") ? entry["acc"].to_s : rule(base, original, "acc", apostrophe, table)
        return rule(Text.lower(acc), acc, "plur", apostrophe, table)
      when "nom"
        return base
      when "plur"
        doubled = (table["double_final"] || {})[base].to_s
        return restore_case(doubled, original) unless doubled.empty?

        return "#{base}#{mark}l#{a}r"
      when "eq", "ins"
        return "#{base}#{mark}l#{a}"
      when "abl", "loc"
        d = HARD_CONSONANTS.include?(last) ? "t" : "d"
        return "#{base}#{mark}#{d}#{a}#{kind == "abl" ? "n" : ""}"
      end

      # gen / dat / acc: the buffer only appears after a vowel-final root (spec 03 section 5)
      buffer = absorb || !ends_vowel ? "" : BUFFERS[kind]
      exempt = ((table["softening_exempt"] || {})[base] || []).include?(kind)
      stem = base
      stem = chars[0...-1].join + SOFTENING[last] if !ends_vowel && !exempt && SOFTENING.key?(last)
      i = I_BY_VOWEL[vowel]

      case kind
      when "gen" then "#{stem}#{mark}#{buffer}#{i}n"
      when "dat" then "#{stem}#{mark}#{buffer}#{a}"
      else "#{stem}#{mark}#{buffer}#{i}"
      end
    end

    # Digits of any script to ASCII, as Python's int() reads them.
    def ascii_digits(s)
      # Nd digits come in runs of ten, 0 to 9, so a digit's value is its distance from the run start.
      s.gsub(/\p{Nd}/) do |d|
        cp = d.ord
        zero = cp
        zero -= 1 while zero.positive? && ND_RE.match?((zero - 1).chr(Encoding::UTF_8))
        ((cp - zero) % 10).to_s
      end
    end

    def number_path(original, core, has_tail, kind, apostrophe, table)
      return original if has_tail # "6." keeps its punctuation, no suffix

      text = core.tr(".", ",")
      reading = Numbers.numwords(Integer(ascii_digits(text.split(",", 2)[0]).sub(/\A\+/, ""), 10)).split
      added = added(reading.last, kind, apostrophe, table)
      sign = ""
      body = text
      if body.start_with?("+", "-")
        sign = body[0]
        body = body[1..]
      end
      "#{sign}#{body}#{apostrophe ? "'" : ""}#{added}"
    end

    # The reading whose last word drives vowel harmony, plus an optional explicit suffix.
    def reading(word)
      bare = word.gsub(/[^A-Za-z]+/, "")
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
      "#{original}#{apostrophe ? "'" : ""}#{added}"
    end

    # The part the suffix adds to last.
    def added(last, kind, apostrophe, table)
      piece = rule(last, last, kind, apostrophe, table)
      piece.start_with?(last) ? piece[last.length..] : piece
    end

    # Re-apply the input's capitalisation: "Ankara" -> "Ankara'dan".
    def restore_case(form, original)
      return form if form.empty? || !starts_upper?(original)

      Text.upper(form[0]) + form[1..]
    end

    def starts_upper?(s)
      !s.empty? && Unicode.upper?(s[0])
    end

    private_class_method :exception_entry, :rule, :ascii_digits, :number_path, :reading, :acronym_path, :added,
                         :restore_case, :starts_upper?
  end
end
