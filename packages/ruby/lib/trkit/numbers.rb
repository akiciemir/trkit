# frozen_string_literal: true

module TrKit
  # Turkish number readings (spec 03 section 9).
  module Numbers
    MAX_NUMBER = 999_999_999

    ONES = %w[sıfır bir iki üç dört beş altı yedi sekiz dokuz].freeze
    TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"].freeze

    module_function

    # numwords(45) == "kırk beş". Floats and decimal strings are read as their whole part.
    # Raises ArgumentError outside -999999999..999999999 or for unreadable strings.
    def numwords(n)
      value = to_int(n)
      if value > MAX_NUMBER || value < -MAX_NUMBER
        raise ArgumentError, "numwords() supports 0..#{MAX_NUMBER}, got #{value}"
      end
      return "eksi #{under_million(-value)}" if value.negative?

      under_million(value)
    end

    def to_int(n)
      case n
      when Integer then n
      when Float
        raise ArgumentError, "numwords() supports 0..#{MAX_NUMBER}, got #{n}" unless n.finite?

        n.to_i
      when String
        n = Unicode.check(n, "numwords")
        # Same quirk as the reference: the sign is stripped before the whole part is read.
        head = Unicode.strip(Unicode.strip(n).sub(/\A[+-]+/, "").split(",", 2)[0].to_s.split(".", 2)[0].to_s)
        # shortcut: ASCII digits only; Python int() also reads other Nd scripts, add a digit table if needed.
        raise ArgumentError, "numwords() cannot read '#{n}' as a number" unless head.match?(/\A[+-]?[0-9]+(?:_[0-9]+)*\z/)

        sign = head.start_with?("-") ? -1 : 1
        sign * Integer(head.sub(/\A[+-]/, "").delete("_"), 10)
      else
        raise TypeError, "numwords() expects an Integer, Float or String, got #{n.class}"
      end
    end

    def under_million(n)
      millions, rest = n.divmod(1_000_000)
      return under_thousand_scale(n) if millions.zero?

      head = "#{numwords(millions)} milyon"
      rest.zero? ? head : "#{head} #{under_thousand_scale(rest)}"
    end

    def under_thousand_scale(n)
      thousands, rest = n.divmod(1000)
      return under_thousand(n) if thousands.zero?

      head = thousands == 1 ? "bin" : "#{numwords(thousands)} bin"
      rest.zero? ? head : "#{head} #{under_thousand(rest)}"
    end

    def under_thousand(n)
      hundreds, rest = n.divmod(100)
      return under_hundred(n) if hundreds.zero?

      head = hundreds == 1 ? "yüz" : "#{ONES[hundreds]} yüz"
      rest.zero? ? head : "#{head} #{under_hundred(rest)}"
    end

    def under_hundred(n)
      tens, ones = n.divmod(10)
      return ONES[ones] if tens.zero?

      ones.zero? ? TENS[tens] : "#{TENS[tens]} #{ONES[ones]}"
    end

    private_class_method :to_int, :under_million, :under_thousand_scale, :under_thousand, :under_hundred
  end
end
