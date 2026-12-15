# frozen_string_literal: true

require "minitest/autorun"
require_relative "../lib/trkit"

class TestTrKit < Minitest::Test
  def test_case
    assert_equal "ılık işık", TrKit.lower("ILIK İŞIK")
    assert_equal "İSTANBUL", TrKit.upper("istanbul")
    assert_equal "Ankara'da İzmir", TrKit.title("ankara'da izmir")
    assert_equal "", TrKit.lower("")
  end

  def test_normalize
    assert_equal "a b", TrKit.clean(" a ​b ")
    assert_equal "cagri isik", TrKit.fold("Çağrı Işık")
    assert_equal "cagri-isik", TrKit.slug("Çağrı Işık")
    assert_equal "ağaç", TrKit.fix_mojibake("aÄŸaÃ§")
  end

  def test_suffix_and_numbers
    assert_equal "kitabı", TrKit.suffix("kitap", "acc")
    assert_equal "Ankara'dan", TrKit.suffix("Ankara", "abl")
    assert_equal "kırk beş", TrKit.numwords(45)
    assert_raises(ArgumentError) { TrKit.suffix("ev", "nope") }
    assert_raises(ArgumentError) { TrKit.numwords(1_000_000_000) }
  end

  def test_search_tokens_stem_deasciify
    assert_equal "istanbul'da", TrKit.search_key("İstanbul'da")
    assert_equal [["kitap", "kitap", "kitap"]], TrKit.search_tokens("kitap !")
    assert_equal [["Ali'nin", 0, 7, "word"], ["3,5", 8, 11, "number"]], TrKit.tokenize("Ali'nin 3,5")
    assert_equal "kitap", TrKit.stem("kitaplarımızdan")
    assert_equal "çalışma", TrKit.deasciify("calisma")
  end

  def test_input_checks
    assert_raises(TypeError) { TrKit.lower(nil) }
    assert_raises(ArgumentError) { TrKit.lower("\xFF".b.force_encoding("UTF-8")) }
    # other encodings are converted, not rejected
    assert_equal "ı", TrKit.lower("I".encode("Windows-1254"))
  end

  # spec 01 P4 and spec 02 P1: idempotency over a Turkish-heavy alphabet
  def test_properties
    pool = "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZâîû'’ ̇́ ​".chars
    rng = Random.new(2026)
    500.times do
      s = Array.new(rng.rand(0..12)) { pool.sample(random: rng) }.join
      assert_equal TrKit.lower(s), TrKit.lower(TrKit.lower(s)), s.inspect
      assert_equal TrKit.upper(s), TrKit.upper(TrKit.lower(s)), s.inspect
      assert_equal TrKit.clean(s), TrKit.clean(TrKit.clean(s)), s.inspect
      assert_equal TrKit.fold(s), TrKit.fold(TrKit.fold(s)), s.inspect
      assert TrKit.slug(s).match?(/\A[a-z0-9-]*\z/), s.inspect
    end
  end

  def test_data
    assert_equal "1.0.0", TrKit.spec_version
    assert_equal "16.0.0", TrKit.unicode_version
    assert_includes TrKit.meilisearch_preset["stopWords"], "ve"
  end
end
