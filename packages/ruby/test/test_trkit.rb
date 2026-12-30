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

  def test_numwords_strings
    { "1.000" => "bin", "1.234,5" => "bin iki yüz otuz dört", "3.14" => "üç", "1.00" => "bir",
      "-5" => "eksi beş", "-0" => "sıfır", " +7 " => "yedi" }.each do |input, want|
      assert_equal want, TrKit.numwords(input), input
    end
    ["", "1_000", "--5", "5.", ".5", "1e3", "٣", "1\n2"].each do |input|
      assert_raises(ArgumentError, input) { TrKit.numwords(input) }
    end
  end

  def test_suffix_contract
    [
      ["çan", "acc", "çanı"], ["şu", "gen", "şunun"],                                       # S1
      ["örgü", "gen", "örgünün"], ["örgü", "dat", "örgüye"], ["örgü", "acc", "örgüyü"],     # S2
      ["örgü", "poss", "örgüsü"], ["ev", "iyelik", "evi"],
      ["araba", "ins", "arabayla"], ["Ankara", "eq", "Ankara'yla"], ["ev", "ins", "evle"],  # S3
      ["6", "ins", "6'yla"],
      ["Zonguldak", "gen", "Zonguldak'ın"], ["Kerkük", "dat", "Kerkük'e"],                  # S4
      ["üç", "gen", "üçün"], ["kırk", "gen", "kırkın"], ["ok", "acc", "oku"],
      ["çelenk", "acc", "çelengi"], ["kepenk", "gen", "kepengin"], ["40", "gen", "40'ın"],
      ["YouTube", "gen", "YouTube'nin"], ["McDonald", "gen", "McDonald'ın"],                # S5, S6
      ["İSTANBUL", "gen", "İSTANBUL'un"], ["TÜİK", "abl", "TÜİK'ten"], ["KİTAP", "acc", "KİTAP'ı"],
      ["Ahmet", "plur", "Ahmetler"], ["Türk", "plur", "Türkler"], ["TÜİK", "plur", "TÜİK'ler"], # S7
      ["1980", "plur", "1980'ler"], ["NATO", "plur", "NATO'lar"],
      ["Ankara", "dim", "Ankara'sılar"], ["TÜİK", "dim", "TÜİK'iler"],
      ["6", "nom", "6"], ["TBMM", "nom", "TBMM"],                                           # S9
      ["3.14", "nom", "3.14"], ["1.000", "dat", "1.000'e"], ["1.234,5", "gen", "1.234,5'ün"], # S10
      ["-5", "dat", "-5'e"], ["KI\u0307TAP", "acc", "KİTAP'ı"]                        # S8, decomposed
    ].each do |word, kind, want|
      assert_equal want, TrKit.suffix(word, kind), "#{word} #{kind}"
    end
    assert_equal "Zonguldakın", TrKit.suffix("Zonguldak", "gen", apostrophe: false)
    assert_equal "٦", TrKit.suffix("٦", "dat")
  end

  def test_results_do_not_alias_input
    %i[nfc nfd fix_mojibake].each do |name|
      input = "abc".dup
      TrKit.public_send(name, input) << "x"
      assert_equal "abc", input, name
      refute_predicate TrKit.public_send(name, "abc".freeze), :frozen?, name
    end
    assert TrKit::Suffix::KINDS.values.all?(&:frozen?)
  end

  def test_slug_negative_max_len
    assert_equal "abc", TrKit.slug("abc def", max_len: -1)
    assert_equal "", TrKit.slug("ev", max_len: -5)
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

  # an insertion sort of the marks took minutes here
  def test_canonical_order_is_fast_on_long_mark_runs
    start = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    above = "\u0301" * 50_000
    below = "\u0316" * 50_000
    assert TrKit.nfd("x#{above}#{below}") == "x#{below}#{above}"
    assert_operator Process.clock_gettime(Process::CLOCK_MONOTONIC) - start, :<, 20
  end

  def test_data
    assert_equal "1.0.0", TrKit.spec_version
    assert_equal "16.0.0", TrKit.unicode_version
    assert_includes TrKit.meilisearch_preset["stopWords"], "ve"
  end
end
