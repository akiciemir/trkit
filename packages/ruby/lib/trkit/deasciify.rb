# frozen_string_literal: true

module TrKit
  # Restores Turkish letters in ASCII-typed text with Deniz Yüret's decision lists (spec 09).
  module Deasciify
    TOGGLE = {
      "c" => "ç", "C" => "Ç", "g" => "ğ", "G" => "Ğ", "i" => "ı", "I" => "İ",
      "o" => "ö", "O" => "Ö", "s" => "ş", "S" => "Ş", "u" => "ü", "U" => "Ü"
    }.freeze

    RIGHT_TURKISH = {
      "ç" => "c", "Ç" => "c", "ğ" => "g", "Ğ" => "g", "ı" => "i", "İ" => "i",
      "ö" => "o", "Ö" => "o", "ş" => "s", "Ş" => "s", "ü" => "u", "Ü" => "u"
    }.freeze

    LEFT_TURKISH = {
      "ç" => "C", "Ç" => "C", "ğ" => "G", "Ğ" => "G", "ı" => "I", "İ" => "i",
      "ö" => "O", "Ö" => "O", "ş" => "S", "Ş" => "S", "ü" => "U", "Ü" => "U"
    }.freeze

    ASCII_ALPHA = /\A[A-Za-z]\z/

    module_function

    def deasciify(s)
      s = Unicode.check(s, "deasciify")
      doc = Data.deasciify_table
      size = Integer(doc["context_size"])
      patterns = doc["patterns"]
      chars = s.chars
      chars.each_index do |i|
        c = chars[i]
        next unless TOGGLE.key?(c)

        m = matches?(patterns[c.downcase], context(chars, i, size), size)
        chars[i] = TOGGLE[c] if m != (c == "I")
      end
      chars.join
    end

    def right(c)
      ASCII_ALPHA.match?(c) ? c.downcase : RIGHT_TURKISH[c]
    end

    def left(c)
      ASCII_ALPHA.match?(c) ? c.downcase : LEFT_TURKISH[c]
    end

    def context(chars, point, size)
      s = Array.new((2 * size) + 1, " ")
      s[size] = "X"
      i = size + 1
      index = point + 1
      space = false
      while i < s.length && !space && index < chars.length
        x = right(chars[index])
        if x.nil?
          i += 1
          space = true
        else
          s[i] = x
          i += 1
          space = false
        end
        index += 1
      end
      s = s[0, i]
      i = size - 1
      index = point - 1
      space = false
      while i >= 0 && index >= 0
        x = left(chars[index])
        if x.nil?
          unless space
            i -= 1
            space = true
          end
        else
          s[i] = x
          i -= 1
          space = false
        end
        index -= 1
      end
      s.join
    end

    def matches?(patterns, context, size)
      rank = 2 * patterns.length
      len = context.length
      (0..size).each do |start|
        ((size + 1)..len).each do |stop|
          r = patterns.fetch(context[start...stop], 0)
          rank = r if r != 0 && r.abs < rank.abs
        end
      end
      rank.positive?
    end

    private_class_method :right, :left, :context, :matches?
  end
end
