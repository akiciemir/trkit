# frozen_string_literal: true

require_relative "lib/trkit/version"

Gem::Specification.new do |spec|
  spec.name = "trkit"
  spec.version = TrKit::VERSION
  spec.authors = ["akiciemir"]
  spec.summary = "Turkish text hygiene: correct casing, normalization, slugs, noun suffixes, search keys, stems."
  spec.description = "Turkish-aware lower/upper/title (I/ı, İ/i), cleaning and folding, slugs, mojibake repair, " \
                     "noun suffixes with vowel harmony, number readings, search keys, tokens, the Snowball " \
                     "Turkish stemmer and a deasciifier. Zero runtime dependencies; same spec and test vectors " \
                     "as the Python, Go, JS, PHP, Java, Rust and C# ports."
  spec.homepage = "https://github.com/akiciemir/trkit"
  spec.license = "Apache-2.0"
  spec.required_ruby_version = ">= 3.1"

  spec.metadata = {
    "homepage_uri" => spec.homepage,
    "source_code_uri" => "https://github.com/akiciemir/trkit/tree/main/packages/ruby",
    "documentation_uri" => "https://github.com/akiciemir/trkit/blob/main/packages/ruby/README.md",
    "bug_tracker_uri" => "https://github.com/akiciemir/trkit/issues",
    "rubygems_mfa_required" => "true"
  }

  spec.files = Dir["lib/**/*.rb", "lib/trkit/snowball/COPYING", "data/json/*.json", "data/unicode/*.json",
                   "data/*.toml", "data/MANIFEST.json", "data/VERSION", "README.md", "README.tr.md", "LICENSE.md",
                   "LICENSE-deasciify.txt"]
  spec.require_paths = ["lib"]
end
