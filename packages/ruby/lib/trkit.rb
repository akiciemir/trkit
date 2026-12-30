# frozen_string_literal: true

require_relative "trkit/version"
require_relative "trkit/data"
require_relative "trkit/unicode"
require_relative "trkit/text"
require_relative "trkit/numbers"
require_relative "trkit/suffix"
require_relative "trkit/deasciify"
require_relative "trkit/snowball/turkish_stemmer"

# Turkish text hygiene: casing, normalisation, suffixes, search keys, tokens, stems.
#
#   TrKit.upper("istanbul")        # => "İSTANBUL"
#   TrKit.suffix("kitap", "acc")   # => "kitabı"
#   TrKit.slug("Çağrı Işık")       # => "cagri-isik"
module TrKit
  module_function

  # --- case (spec 01)

  def lower(s) = Text.lower(s)
  def upper(s) = Text.upper(s)
  def title(s) = Text.title(s)
  def casefold(s, diacritics: false) = Text.casefold(s, diacritics: diacritics)

  # --- normalize (spec 02)

  def nfc(s) = Text.nfc(s)
  def nfd(s) = Text.nfd(s)
  def clean(s, **opts) = Text.clean(s, **opts)
  def fold(s, diacritics: false) = Text.fold(s, diacritics: diacritics)
  def slug(s, **opts) = Text.slug(s, **opts)
  def fix_mojibake(s) = Text.fix_mojibake(s)
  def normalize(s, **opts) = Text.normalize(s, **opts)

  # --- suffix and numbers (spec 03)

  def suffix(word, kind, apostrophe: true) = Suffix.add(word, kind, apostrophe: apostrophe)
  def numwords(n) = Numbers.numwords(n)

  # --- search (spec 04), tokens (spec 07), stem (spec 08), deasciify (spec 09)

  def search_key(token) = Text.search_key(token)
  def stem_f5(token) = Text.stem_f5(token)
  def search_tokens(text) = Text.search_tokens(text)
  def meilisearch_preset = Text.meilisearch_preset
  def tokenize(s) = Text.tokenize(s)
  def stem(word) = Text.stem(word)
  def deasciify(s) = Deasciify.deasciify(s)

  # --- data (spec 05)

  def spec_version = Data.spec_version
  def unicode_version = Data.unicode_version
  def data_manifest = Data.data_manifest
end
