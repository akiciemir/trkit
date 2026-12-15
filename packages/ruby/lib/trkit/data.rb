# frozen_string_literal: true

require "json"

module TrKit
  # Normative data (spec 05), read from the packaged JSON copies of data/*.toml.
  module Data
    SPEC_VERSION = "1.0.0"

    # spec 05 section 8: abuse guards
    MAX_DATA_BYTES = 2 * 1024 * 1024
    MAX_KEYS = 100_000

    @cache = {}

    module_function

    def data_path
      File.expand_path("../../data", __dir__)
    end

    def spec_version = SPEC_VERSION

    # Unicode version of the packaged tables (data/unicode/nfc.json).
    def unicode_version = Unicode.tables["version"]

    # words, softening_exempt, no_buffer, double_final, repair
    def exceptions = load("exceptions")

    # e.g. "Ç" => "çe"
    def letters = load("letters")["letter"] || {}

    # e.g. "TBMM" => "tebe emme emme"
    def abbreviations = load("abbreviations")["abbr"] || {}

    # stopwords, already folded to ASCII
    def stopwords = load("stopwords.tr")["list"] || []

    # deasciify decision lists (spec 09)
    def deasciify_table = load("deasciify")

    # Copy of the exception table merged with caller overrides.
    def load_exceptions(overrides)
      merged = exceptions.dup
      overrides.each do |section, values|
        section = section.to_s
        merged[section] = if values.is_a?(Hash) && merged[section].is_a?(Hash)
                            merged[section].merge(values.transform_keys(&:to_s))
                          else
                            values
                          end
      end
      merged
    end

    # parsed MANIFEST.json
    def data_manifest
      path = File.join(data_path, "MANIFEST.json")
      raise IOError, "missing MANIFEST.json" unless File.file?(path)

      decode(path)
    end

    def load(name)
      @cache[name] ||= begin
        path = File.join(data_path, "json", "#{name}.json")
        raise IOError, "missing data file: #{name}.json" unless File.file?(path)

        size = File.size(path)
        raise IOError, "#{name}.json exceeds #{MAX_DATA_BYTES} bytes (#{size})" if size > MAX_DATA_BYTES

        doc = decode(path)
        raise IOError, "#{name}.json: missing 'schema' field (version mismatch)" unless doc.key?("schema")
        if doc.key?("spec") && doc["spec"] != SPEC_VERSION
          warn "#{name}.json: spec #{doc["spec"]} != port spec #{SPEC_VERSION}"
        end
        count = doc.values.sum { |v| v.is_a?(Hash) || v.is_a?(Array) ? v.length : 0 }
        raise IOError, "#{name}.json: #{count} keys exceeds the #{MAX_KEYS} limit" if count > MAX_KEYS

        deep_freeze(doc)
      end
    end

    def decode(path)
      doc = JSON.parse(File.read(path, encoding: "UTF-8"))
      raise IOError, "#{path}: expected a JSON object" unless doc.is_a?(Hash)

      doc
    rescue JSON::ParserError => e
      raise IOError, "#{path}: #{e.message}"
    end

    def deep_freeze(value)
      case value
      when Hash then value.each_value { |v| deep_freeze(v) }
      when Array then value.each { |v| deep_freeze(v) }
      end
      value.freeze
    end

    private_class_method :load, :decode, :deep_freeze
  end
end
