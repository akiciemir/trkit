<?php

declare(strict_types=1);

namespace TrKit;

use JsonException;
use RuntimeException;

/**
 * Normative data (spec 05), read from the packaged JSON copies of data/*.toml.
 */
final class Data
{
    public const SPEC_VERSION = '1.0.0';

    // spec 05 section 8: abuse guards
    private const MAX_DATA_BYTES = 2 * 1024 * 1024;
    private const MAX_KEYS = 100_000;

    /** @var array<string, array<string, mixed>> */
    private static array $cache = [];

    public static function dataPath(): string
    {
        return dirname(__DIR__) . '/data';
    }

    public static function specVersion(): string
    {
        return self::SPEC_VERSION;
    }

    /** Unicode version of the packaged tables (data/unicode/nfc.json). */
    public static function unicodeVersion(): string
    {
        return Unicode::tables()['version'];
    }

    /** @return array<string, mixed> words, softening_exempt, no_buffer, double_final, repair */
    public static function exceptions(): array
    {
        return self::load('exceptions');
    }

    /** @return array<string, string> e.g. "Ç" => "çe" */
    public static function letters(): array
    {
        return self::load('letters')['letter'] ?? [];
    }

    /** @return array<string, string|array<string, string>> e.g. "TBMM" => "tebe emme emme" */
    public static function abbreviations(): array
    {
        return self::load('abbreviations')['abbr'] ?? [];
    }

    /** @return list<string> stopwords, already folded to ASCII */
    public static function stopwords(): array
    {
        return self::load('stopwords.tr')['list'] ?? [];
    }

    /** @return array<string, mixed> deasciify decision lists (spec 09) */
    public static function deasciifyTable(): array
    {
        return self::load('deasciify');
    }

    /**
     * Copy of the exception table merged with caller overrides.
     *
     * @param array<string, mixed> $overrides
     * @return array<string, mixed>
     */
    public static function loadExceptions(array $overrides): array
    {
        $merged = self::exceptions();
        foreach ($overrides as $section => $values) {
            // [] and {"0": ..} are PHP lists too, so the shipped section decides
            if (is_array($values) && is_array($merged[$section] ?? null) && !array_is_list($merged[$section])) {
                $merged[$section] = array_replace($merged[$section], $values);
            } else {
                $merged[$section] = $values;
            }
        }

        return $merged;
    }

    /** @return array<string, mixed> parsed MANIFEST.json */
    public static function dataManifest(): array
    {
        $path = self::dataPath() . '/MANIFEST.json';
        if (!is_file($path)) {
            throw new RuntimeException('missing MANIFEST.json');
        }

        return self::decode($path);
    }

    /** @return array<string, mixed> */
    private static function load(string $name): array
    {
        if (isset(self::$cache[$name])) {
            return self::$cache[$name];
        }
        $path = self::dataPath() . "/json/$name.json";
        if (!is_file($path)) {
            throw new RuntimeException("missing data file: $name.json");
        }
        $size = (int) filesize($path);
        if ($size > self::MAX_DATA_BYTES) {
            throw new RuntimeException("$name.json exceeds " . self::MAX_DATA_BYTES . " bytes ($size)");
        }
        $doc = self::decode($path);
        if (!array_key_exists('schema', $doc)) {
            throw new RuntimeException("$name.json: missing 'schema' field (version mismatch)");
        }
        if (isset($doc['spec']) && $doc['spec'] !== self::SPEC_VERSION) {
            trigger_error("$name.json: spec {$doc['spec']} != port spec " . self::SPEC_VERSION, E_USER_WARNING);
        }
        $count = 0;
        foreach ($doc as $value) {
            if (is_array($value)) {
                $count += count($value);
            }
        }
        if ($count > self::MAX_KEYS) {
            throw new RuntimeException("$name.json: $count keys exceeds the " . self::MAX_KEYS . ' limit');
        }

        return self::$cache[$name] = $doc;
    }

    /** @return array<string, mixed> */
    private static function decode(string $path): array
    {
        $raw = file_get_contents($path);
        if ($raw === false) {
            throw new RuntimeException("cannot read $path");
        }
        try {
            $doc = json_decode($raw, true, 512, JSON_THROW_ON_ERROR);
        } catch (JsonException $exc) {
            throw new RuntimeException("$path: " . $exc->getMessage(), 0, $exc);
        }
        if (!is_array($doc)) {
            throw new RuntimeException("$path: expected a JSON object");
        }

        return $doc;
    }
}
