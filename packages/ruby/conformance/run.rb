# frozen_string_literal: true

# trkit conformance runner (Ruby port), spec 06.
#
#     ruby conformance/run.rb [--data <dir>] [--module <name>]... [--json] [--quiet]
#
# Exit codes: 0 all records matched (or only xfail), 1 at least one real
# mismatch, 2 vector unreadable / schema error / version mismatch.

require "json"
require_relative "../lib/trkit"

class VectorError < StandardError; end

FUNCTIONS = {
  "lower" => ->(s) { TrKit.lower(s) },
  "upper" => ->(s) { TrKit.upper(s) },
  "title" => ->(s) { TrKit.title(s) },
  "casefold" => ->(s, **o) { TrKit.casefold(s, **o) },
  "nfc" => ->(s) { TrKit.nfc(s) },
  "nfd" => ->(s) { TrKit.nfd(s) },
  "clean" => ->(s, **o) { TrKit.clean(s, **o) },
  "fold" => ->(s, **o) { TrKit.fold(s, **o) },
  "normalize" => ->(s, **o) { TrKit.normalize(s, **o) },
  "slug" => ->(s, **o) { TrKit.slug(s, **o) },
  "fix_mojibake" => ->(s) { TrKit.fix_mojibake(s) },
  # suffix vectors carry [word, kind] in one `in` field
  "suffix" => ->(i, **o) { TrKit.suffix(i[0], i[1], **o) },
  "numwords" => ->(n) { TrKit.numwords(n) },
  "search_key" => ->(s) { TrKit.search_key(s) },
  "stem_f5" => ->(s) { TrKit.stem_f5(s) },
  "search_tokens" => ->(s) { TrKit.search_tokens(s) },
  "meilisearch_preset" => ->(_ = nil) { TrKit.meilisearch_preset },
  "tokenize" => ->(s) { TrKit.tokenize(s) },
  "stem" => ->(s) { TrKit.stem(s) },
  "deasciify" => ->(s) { TrKit.deasciify(s) }
}.freeze

# Order-insensitive for JSON objects, order-sensitive for lists, strict on scalar types.
def canon(value)
  case value
  when Hash then value.sort_by { |k, _| k.to_s }.to_h { |k, v| [k.to_s, canon(v)] }
  when Array then value.map { |v| canon(v) }
  else value
  end
end

def run_file(path)
  begin
    doc = JSON.parse(File.read(path, encoding: "UTF-8"))
  rescue SystemCallError, JSON::ParserError => e
    raise VectorError, "#{path}: #{e.message}"
  end
  %w[spec unicode module cases].each do |field|
    raise VectorError, "#{path}: missing '#{field}'" unless doc.is_a?(Hash) && doc.key?(field)
  end
  raise VectorError, "#{path}: spec #{doc["spec"]} != port #{TrKit.spec_version}" if doc["spec"] != TrKit.spec_version

  cases = doc["cases"]
  raise VectorError, "#{path}: 'cases' must be a non-empty list" unless cases.is_a?(Array) && !cases.empty?

  mismatches = []
  passed = 0
  xfail = 0
  cases.each_with_index do |c, i|
    index = i + 1
    %w[fn in out].each do |field|
      raise VectorError, "#{path}: case ##{index} missing '#{field}'" unless c.is_a?(Hash) && c.key?(field)
    end
    fn = FUNCTIONS[c["fn"]] or raise VectorError, "#{path}: unknown fn '#{c["fn"]}'"
    opts = (c["opts"] || {}).transform_keys(&:to_sym)
    actual = begin
      opts.empty? ? fn.call(c["in"]) : fn.call(c["in"], **opts)
    rescue StandardError => e
      "#{e.class}: #{e.message}"
    end
    if canon(actual) == canon(c["out"])
      passed += 1
    elsif c["xfail"] == true
      xfail += 1
    else
      mismatches << { "index" => index, "fn" => c["fn"], "in" => c["in"], "expected" => c["out"],
                      "actual" => actual, "note" => c["note"] || "" }
    end
  end
  { "module" => doc["module"], "file" => File.basename(path), "total" => cases.length, "passed" => passed,
    "failed" => mismatches.length, "xfail" => xfail, "mismatches" => mismatches }
end

def main(argv)
  data = File.expand_path("../data", __dir__)
  modules = []
  as_json = false
  quiet = false
  args = argv.dup
  until args.empty?
    arg = args.shift
    if arg.start_with?("--") && arg.include?("=")
      arg, value = arg.split("=", 2)
      args.unshift(value)
    end
    case arg
    when "--data", "--module"
      value = args.shift
      if value.nil?
        warn "#{arg} needs a value"
        return 2
      end
      arg == "--data" ? data = value : modules << value
    when "--json" then as_json = true
    when "--quiet" then quiet = true
    else
      warn "usage: run.rb [--data <dir>] [--module <name>] [--json] [--quiet]"
      return 2
    end
  end

  unless File.directory?(data)
    warn "data directory not found: #{data}"
    return 2
  end
  # suffix.corpus.json is repo-only (PLAN section 10), not a conformance vector
  paths = Dir.glob(File.join(data, "vectors", "*.json")).reject { |p| File.basename(p) == "suffix.corpus.json" }.sort
  paths.select! { |p| modules.include?(File.basename(p, ".json")) } unless modules.empty?
  if paths.empty?
    warn "no vector files selected"
    return 2
  end

  begin
    reports = paths.map { |p| run_file(p) }
  rescue VectorError => e
    warn e.message
    return 2
  end

  failed = reports.sum { |r| r["failed"] }
  total = reports.sum { |r| r["total"] }
  if as_json
    puts JSON.generate({ "spec" => TrKit.spec_version, "unicode" => TrKit.unicode_version, "total" => total,
                         "passed" => total - failed, "failed" => failed, "reports" => reports })
  else
    reports.each do |r|
      status = r["failed"].zero? ? "ok" : "FAIL"
      xfail = r["xfail"].positive? ? " (#{r["xfail"]} xfail)" : ""
      puts "#{status.ljust(4)} #{r["file"].ljust(18)} #{r["passed"]}/#{r["total"]}#{xfail}" unless quiet
      next if quiet && r["failed"].zero?

      r["mismatches"].each do |m|
        puts "  ##{m["index"]} #{m["fn"]}(#{JSON.generate(m["in"])}) expected #{JSON.generate(m["expected"])} " \
             "got #{JSON.generate(m["actual"])} #{m["note"]}"
      end
    end
    puts "#{total - failed}/#{total} passed"
  end
  failed.zero? ? 0 : 1
end

$stdout.binmode if Gem.win_platform?
exit main(ARGV)
