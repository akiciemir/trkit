<?php

/**
 * trkit conformance runner (PHP port), spec 06.
 *
 *     php conformance/run.php [--data <dir>] [--module <name>]... [--json] [--quiet]
 *
 * Exit codes: 0 all records matched (or only xfail), 1 at least one real
 * mismatch, 2 vector unreadable / schema error / version mismatch.
 */

declare(strict_types=1);

require dirname(__DIR__) . '/autoload.php';

use TrKit\Data;
use TrKit\Numbers;
use TrKit\Suffix;
use TrKit\Text;

final class VectorError extends RuntimeException
{
}

/** @return array<string, Closure> */
function functions(): array
{
    return [
        'lower' => Text::lower(...),
        'upper' => Text::upper(...),
        'title' => Text::title(...),
        'casefold' => Text::casefold(...),
        'nfc' => Text::nfc(...),
        'nfd' => Text::nfd(...),
        'clean' => Text::clean(...),
        'fold' => Text::fold(...),
        'normalize' => Text::normalize(...),
        'slug' => Text::slug(...),
        'fix_mojibake' => Text::fixMojibake(...),
        // suffix vectors carry [word, kind] in one `in` field
        'suffix' => static fn (array $in, mixed ...$opts): string => Suffix::add($in[0], $in[1], ...$opts),
        'numwords' => Numbers::numwords(...),
        'search_key' => Text::searchKey(...),
        'stem_f5' => Text::stemF5(...),
        'search_tokens' => Text::searchTokens(...),
        'meilisearch_preset' => static fn (mixed $in = null): array => Text::meilisearchPreset(),
        'tokenize' => Text::tokenize(...),
        'stem' => Text::stem(...),
        'deasciify' => Text::deasciify(...),
    ];
}

/** Order-insensitive for JSON objects, order-sensitive for lists, strict on scalar types. */
function canon(mixed $value): mixed
{
    if (!is_array($value)) {
        return $value;
    }
    if (!array_is_list($value)) {
        ksort($value, SORT_STRING);
    }

    return array_map(canon(...), $value);
}

/** @param array<string, mixed> $opts */
function namedArgs(array $opts): array
{
    $out = [];
    foreach ($opts as $key => $value) {
        $out[preg_replace_callback('/_([a-z])/', static fn (array $m): string => strtoupper($m[1]), (string) $key)] = $value;
    }

    return $out;
}

/** @return array<string, mixed> */
function runFile(string $path): array
{
    $raw = @file_get_contents($path);
    if ($raw === false) {
        throw new VectorError("$path: cannot read");
    }
    try {
        $doc = json_decode($raw, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $exc) {
        throw new VectorError("$path: " . $exc->getMessage());
    }
    foreach (['spec', 'unicode', 'module', 'cases'] as $field) {
        if (!is_array($doc) || !array_key_exists($field, $doc)) {
            throw new VectorError("$path: missing '$field'");
        }
    }
    if ($doc['spec'] !== Data::specVersion()) {
        throw new VectorError("$path: spec {$doc['spec']} != port " . Data::specVersion());
    }
    if (!is_array($doc['cases']) || $doc['cases'] === [] || !array_is_list($doc['cases'])) {
        throw new VectorError("$path: 'cases' must be a non-empty list");
    }

    $functions = functions();
    $mismatches = [];
    $passed = 0;
    $xfail = 0;
    foreach ($doc['cases'] as $i => $case) {
        $index = $i + 1;
        foreach (['fn', 'in', 'out'] as $field) {
            if (!is_array($case) || !array_key_exists($field, $case)) {
                throw new VectorError("$path: case #$index missing '$field'");
            }
        }
        $fn = $functions[$case['fn']] ?? null;
        if ($fn === null) {
            throw new VectorError("$path: unknown fn '{$case['fn']}'");
        }
        try {
            $actual = $fn($case['in'], ...namedArgs($case['opts'] ?? []));
        } catch (Throwable $exc) {
            $actual = get_class($exc) . ': ' . $exc->getMessage();
        }
        if (canon($actual) === canon($case['out'])) {
            $passed++;
            continue;
        }
        if (($case['xfail'] ?? false) === true) {
            $xfail++;
            continue;
        }
        $mismatches[] = [
            'index' => $index,
            'fn' => $case['fn'],
            'in' => $case['in'],
            'expected' => $case['out'],
            'actual' => $actual,
            'note' => $case['note'] ?? '',
        ];
    }

    return [
        'module' => $doc['module'],
        'file' => basename($path),
        'total' => count($doc['cases']),
        'passed' => $passed,
        'failed' => count($mismatches),
        'xfail' => $xfail,
        'mismatches' => $mismatches,
    ];
}

function main(array $argv): int
{
    $data = dirname(__DIR__) . '/data';
    $modules = [];
    $asJson = false;
    $quiet = false;
    $args = array_slice($argv, 1);
    while ($args !== []) {
        $arg = array_shift($args);
        if (str_contains($arg, '=') && str_starts_with($arg, '--')) {
            [$arg, $value] = explode('=', $arg, 2);
            array_unshift($args, $value);
        }
        switch ($arg) {
            case '--data':
            case '--module':
                $value = array_shift($args);
                if ($value === null) {
                    fwrite(STDERR, "$arg needs a value\n");

                    return 2;
                }
                if ($arg === '--data') {
                    $data = $value;
                } else {
                    $modules[] = $value;
                }
                break;
            case '--json':
                $asJson = true;
                break;
            case '--quiet':
                $quiet = true;
                break;
            default:
                fwrite(STDERR, "usage: run.php [--data <dir>] [--module <name>] [--json] [--quiet]\n");

                return 2;
        }
    }

    if (!is_dir($data)) {
        fwrite(STDERR, "data directory not found: $data\n");

        return 2;
    }
    $paths = glob(rtrim($data, '/\\') . '/vectors/*.json') ?: [];
    // suffix.corpus.json is repo-only (PLAN §10), not a conformance vector
    $paths = array_values(array_filter($paths, static fn (string $p): bool => basename($p) !== 'suffix.corpus.json'));
    sort($paths, SORT_STRING);
    if ($modules !== []) {
        $paths = array_values(array_filter($paths, static fn (string $p): bool => in_array(basename($p, '.json'), $modules, true)));
    }
    if ($paths === []) {
        fwrite(STDERR, "no vector files selected\n");

        return 2;
    }

    $reports = [];
    try {
        foreach ($paths as $path) {
            $reports[] = runFile($path);
        }
    } catch (VectorError $exc) {
        fwrite(STDERR, $exc->getMessage() . "\n");

        return 2;
    }

    $failed = array_sum(array_column($reports, 'failed'));
    $total = array_sum(array_column($reports, 'total'));
    $flags = JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES;

    if ($asJson) {
        echo json_encode([
            'spec' => Data::specVersion(),
            'unicode' => Data::unicodeVersion(),
            'total' => $total,
            'passed' => $total - $failed,
            'failed' => $failed,
            'xfail' => array_sum(array_column($reports, 'xfail')),
            'files' => $reports,
        ], $flags | JSON_PRETTY_PRINT), "\n";
    } elseif (!$quiet) {
        foreach ($reports as $report) {
            $line = ($report['failed'] === 0 ? 'PASS' : 'FAIL') . " {$report['file']} {$report['passed']}/{$report['total']}";
            if ($report['xfail'] > 0) {
                $line .= " ({$report['xfail']} xfail)";
            }
            if ($report['failed'] > 0) {
                $line .= " ({$report['failed']} mismatch)";
            }
            echo $line, "\n";
            foreach (array_slice($report['mismatches'], 0, 20) as $m) {
                echo "  #{$m['index']}  {$m['fn']}  in=", json_encode($m['in'], $flags),
                    ' expected=', json_encode($m['expected'], $flags),
                    ' got=', json_encode($m['actual'], $flags), "\n";
            }
        }
    }

    return $failed > 0 ? 1 : 0;
}

exit(main($argv));
