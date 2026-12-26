# frozen_string_literal: true

require "json"

module TrKit
  # UTF-8, code point and Unicode normalisation helpers.
  #
  # NFC/NFD and the simple case mappings come from the generated table in
  # data/unicode/nfc.json, the same Unicode version as the Python reference, rather
  # than from String#unicode_normalize, which follows Ruby's own Unicode version.
  #
  # @api private
  module Unicode
    HANGUL_S_BASE = 0xAC00
    HANGUL_S_COUNT = 11_172
    HANGUL_L_BASE = 0x1100
    HANGUL_V_BASE = 0x1161
    HANGUL_T_BASE = 0x11A7
    HANGUL_L_COUNT = 19
    HANGUL_V_COUNT = 21
    HANGUL_T_COUNT = 28
    HANGUL_N_COUNT = 588

    # Python str.isspace() set, as a regex character class.
    SPACE_CLASS = "[\\t\\n\\v\\f\\r\\x1C-\\x1F \\u0085\\u00A0\\u1680\\u2000-\\u200A\\u2028\\u2029\\u202F\\u205F\\u3000]"
    SPACE_RE = /\A#{SPACE_CLASS}\z/
    STRIP_RE = /\A#{SPACE_CLASS}+|#{SPACE_CLASS}+\z/

    # Python str.isdigit(): Nd plus the Numeric_Type=Digit code points (superscripts, circled digits).
    DIGIT_RE = /\A[\p{Nd}²-³¹፩-፱᧚⁰⁴-⁹₀-₉①-⑨⑴-⑼⒈-⒐⓪⓵-⓽⓿❶-❾➀-➈➊-➒\u{10A40}-\u{10A43}\u{10E60}-\u{10E68}\u{11052}-\u{1105A}\u{1F100}-\u{1F10A}]\z/
    # Python str.isupper() for one code point: Lu plus Other_Uppercase.
    UPPER_RE = /\A[\p{Lu}Ⅰ-ⅯⒶ-Ⓩ\u{1F130}-\u{1F149}\u{1F150}-\u{1F169}\u{1F170}-\u{1F189}]\z/
    LETTER_RE = /\A\p{L}\z/
    ALNUM_RE = /\A[\p{L}\p{N}]\z/

    module_function

    def tables
      @tables ||= begin
        path = File.join(Data.data_path, "unicode", "nfc.json")
        raise IOError, "missing Unicode table: #{path}" unless File.file?(path)

        doc = JSON.parse(File.read(path, encoding: "UTF-8"))
        unless doc.is_a?(Hash) && %w[decompose compose ccc].all? { |k| doc.key?(k) }
          raise IOError, "malformed Unicode table: #{path}"
        end

        int_keys = ->(h) { h.to_h { |k, v| [Integer(k), v] } }
        {
          "version" => doc["version"],
          "decompose" => int_keys.call(doc["decompose"]),
          "compose" => doc["compose"].to_h { |k, v| [k.split(",").map { |x| Integer(x) }, v] },
          "ccc" => int_keys.call(doc["ccc"]),
          "lower" => int_keys.call(doc["lower"] || {}),
          "upper" => int_keys.call(doc["upper"] || {})
        }.freeze
      end
    end

    # Accepts a String in any encoding that converts to valid UTF-8; returns it as UTF-8.
    # Always a new object, so a result never aliases the caller's string.
    def check(s, fn)
      raise TypeError, "#{fn}() expects a String, got #{s.class}" unless s.is_a?(String)

      s = s.encoding == Encoding::UTF_8 ? s.dup : s.encode(Encoding::UTF_8)
      raise ArgumentError, "#{fn}() expects valid UTF-8" unless s.valid_encoding?

      s
    rescue EncodingError
      raise ArgumentError, "#{fn}() expects valid UTF-8"
    end

    def from_cps(cps)
      cps.pack("U*")
    end

    def lower_cp(cp)
      tables["lower"].fetch(cp, cp)
    end

    def upper_cp(cp)
      tables["upper"].fetch(cp, cp)
    end

    def ccc(cp)
      tables["ccc"].fetch(cp, 0)
    end

    def nfc(s)
      return s if s.ascii_only?

      from_cps(compose(reorder(decompose(s))))
    end

    def nfd(s)
      return s if s.ascii_only?

      from_cps(reorder(decompose(s)))
    end

    def normalize_form(s, form)
      return s if form.nil? || form == ""

      case form
      when "NFC" then nfc(s)
      when "NFD" then nfd(s)
      when "NFKC", "NFKD" then s.unicode_normalize(form.downcase.to_sym)
      else raise ArgumentError, "unknown normalization form: #{form}"
      end
    end

    def decompose(s)
      out = []
      s.each_codepoint { |cp| decompose_cp(cp, out) }
      out
    end

    def decompose_cp(cp, out)
      if cp >= HANGUL_S_BASE && cp < HANGUL_S_BASE + HANGUL_S_COUNT
        index = cp - HANGUL_S_BASE
        out << (HANGUL_L_BASE + (index / HANGUL_N_COUNT))
        out << (HANGUL_V_BASE + ((index % HANGUL_N_COUNT) / HANGUL_T_COUNT))
        trailing = index % HANGUL_T_COUNT
        out << (HANGUL_T_BASE + trailing) unless trailing.zero?
        return
      end
      parts = tables["decompose"][cp]
      if parts.nil?
        out << cp
      else
        parts.each { |part| decompose_cp(part, out) }
      end
    end

    # Canonical ordering (UAX #15): stable sort of non-starters by ccc.
    def reorder(cps)
      out = []
      cps.each do |cp|
        cc = ccc(cp)
        if cc.zero?
          out << cp
          next
        end
        i = out.length - 1
        while i >= 0
          previous = ccc(out[i])
          break if previous.zero? || previous <= cc

          i -= 1
        end
        out.insert(i + 1, cp)
      end
      out
    end

    # Canonical composition (UAX #15) including Hangul L+V and LV+T.
    def compose(cps)
      out = []
      starter = -1
      last_cc = 0
      cps.each do |cp|
        cc = ccc(cp)
        if starter >= 0 && (last_cc < cc || last_cc.zero?)
          composed = compose_pair(out[starter], cp)
          if composed
            out[starter] = composed
            next
          end
        end
        starter = out.length if cc.zero?
        last_cc = cc
        out << cp
      end
      out
    end

    def compose_pair(left, right)
      if left >= HANGUL_L_BASE && left < HANGUL_L_BASE + HANGUL_L_COUNT &&
         right >= HANGUL_V_BASE && right < HANGUL_V_BASE + HANGUL_V_COUNT
        lv = ((left - HANGUL_L_BASE) * HANGUL_V_COUNT) + (right - HANGUL_V_BASE)
        return HANGUL_S_BASE + (lv * HANGUL_T_COUNT)
      end
      if left >= HANGUL_S_BASE && left < HANGUL_S_BASE + HANGUL_S_COUNT &&
         ((left - HANGUL_S_BASE) % HANGUL_T_COUNT).zero? &&
         right > HANGUL_T_BASE && right < HANGUL_T_BASE + HANGUL_T_COUNT
        return left + (right - HANGUL_T_BASE)
      end

      tables["compose"][[left, right]]
    end

    def letter?(ch) = LETTER_RE.match?(ch)
    def digit?(ch) = DIGIT_RE.match?(ch)
    def alnum?(ch) = ALNUM_RE.match?(ch)
    def upper?(ch) = UPPER_RE.match?(ch)
    def space?(ch) = SPACE_RE.match?(ch)

    # Python str.strip() with no argument.
    def strip(s)
      s.gsub(STRIP_RE, "")
    end
  end
end
