# frozen_string_literal: true

module TrKit
  module Snowball
    # Snowball runtime (port of the 3.2.0 JS base-stemmer). The buffer is an array of
    # code points, so cursors count code points as libstemmer does.
    class BaseStemmer
      # among entries: [string, result] or [string, result, substring_i]
      def self.among(entries)
        entries.map { |s, *rest| [s.codepoints.freeze, *rest].freeze }.freeze
      end

      def stem(word)
        @current = word.codepoints
        @c = 0
        @limit = @current.length
        @limit_backward = 0
        @bra = 0
        @ket = 0
        stem_impl
        @current.pack("U*")
      end

      private

      def in_set?(s, min, max, ch)
        return false if ch > max || ch < min

        ch -= min
        s.fetch(ch >> 3, 0).anybits?(1 << (ch & 7))
      end

      def in_grouping_b(s, min, max)
        return false if @c <= @limit_backward
        return false unless in_set?(s, min, max, @current[@c - 1])

        @c -= 1
        true
      end

      def out_grouping_b(s, min, max)
        return false if @c <= @limit_backward
        return false if in_set?(s, min, max, @current[@c - 1])

        @c -= 1
        true
      end

      def go_out_grouping(s, min, max)
        while @c < @limit
          return true if in_set?(s, min, max, @current[@c])

          @c += 1
        end
        false
      end

      def go_out_grouping_b(s, min, max)
        while @c > @limit_backward
          return true if in_set?(s, min, max, @current[@c - 1])

          @c -= 1
        end
        false
      end

      def eq_s(s)
        cps = s.codepoints
        return false if @limit - @c < cps.length
        return false unless @current[@c, cps.length] == cps

        @c += cps.length
        true
      end

      def eq_s_b(s)
        cps = s.codepoints
        return false if @c - @limit_backward < cps.length
        return false unless @current[@c - cps.length, cps.length] == cps

        @c -= cps.length
        true
      end

      def find_among_b(v)
        i = 0
        j = v.length
        c = @c
        lb = @limit_backward
        common_i = 0
        common_j = 0
        first_key_inspected = false
        loop do
          k = i + ((j - i) >> 1)
          diff = 0
          common = [common_i, common_j].min
          s = v[k][0]
          (s.length - 1 - common).downto(0) do |i2|
            if c - common == lb
              diff = -1
              break
            end
            diff = @current[c - 1 - common] - s[i2]
            break if diff != 0

            common += 1
          end
          if diff.negative?
            j = k
            common_j = common
          else
            i = k
            common_i = common
          end
          next unless j - i <= 1
          break if i.positive? || j == i || first_key_inspected

          first_key_inspected = true
        end
        loop do
          w = v[i]
          len = w[0].length
          if common_i >= len
            @c = c - len
            return w[1]
          end
          return 0 if w[2].nil? || w[2].zero?

          i -= w[2]
        end
      end

      def replace_s(c_bra, c_ket, s)
        cps = s.codepoints
        adjustment = cps.length - (c_ket - c_bra)
        @current[c_bra...c_ket] = cps
        @limit += adjustment
        if @c >= c_ket
          @c += adjustment
        elsif @c > c_bra
          @c = c_bra
        end
        adjustment
      end

      def slice_from(s)
        replace_s(@bra, @ket, s)
        @ket = @bra + s.codepoints.length
      end

      def slice_del
        slice_from("")
      end
    end
  end
end
