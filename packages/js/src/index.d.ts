export type Form = 'NFC' | 'NFD' | 'NFKC' | 'NFKD' | null;

// Options accept both camelCase and the spec's snake_case keys.
export interface CleanOptions {
  form?: Form;
  collapseSpaces?: boolean;
  collapse_spaces?: boolean;
  trim?: boolean;
  directions?: boolean;
  keepZwnj?: boolean;
  keep_zwnj?: boolean;
}

export interface NormalizeOptions extends CleanOptions {
  mojibake?: boolean;
  fold?: boolean;
  stripDiacritics?: boolean;
  strip_diacritics?: boolean;
}

export interface FoldOptions {
  diacritics?: boolean;
}

export interface SlugOptions extends CleanOptions {
  sep?: string;
  keep?: string;
  maxLen?: number | null;
  max_len?: number | null;
  minLen?: number;
  min_len?: number;
}

export interface SuffixOptions {
  apostrophe?: boolean;
}

export type SuffixKind =
  | 'nom' | 'gen' | 'dat' | 'abl' | 'loc' | 'eq' | 'ins' | 'acc' | 'poss' | 'plur' | 'dim';

export type SearchToken = [display: string, key: string, stem: string];

export type TokenKind = 'word' | 'number' | 'punct';
export type Token = [text: string, start: number, end: number, kind: TokenKind];

export interface MeilisearchPreset {
  stopWords: string[];
  synonyms: Record<string, string[]>;
  typoTolerance: {
    enabled: boolean;
    minWordSizeForTypos: { oneTypo: number; twoTypos: number };
    disableOnWords: string[];
  };
  separatorToIndex: string[];
  prefixSearch: string;
}

export interface ManifestEntry {
  path: string;
  sha256: string;
  bytes: number;
}

export interface DataManifest {
  [key: string]: unknown;
  files: ManifestEntry[];
}

export declare const SPEC_VERSION: string;
export declare const UNICODE_VERSION: string;
export declare const APOSTROPHES: readonly string[];
export declare const SUFFIX_KINDS: Readonly<Record<SuffixKind, readonly string[]>>;

export declare function lower(s: string): string;
export declare function upper(s: string): string;
export declare function title(s: string): string;
export declare function casefold(s: string, opts?: FoldOptions): string;
export declare function nfc(s: string): string;
export declare function nfd(s: string): string;
export declare function clean(s: string, opts?: CleanOptions): string;
export declare function normalize(s: string, opts?: NormalizeOptions): string;
export declare function fold(s: string, opts?: FoldOptions): string;
export declare function slug(s: string, opts?: SlugOptions): string;
export declare function fixMojibake(s: string): string;

export declare function canonicalKind(kind: string): SuffixKind;
export declare function suffix(word: string, kind: SuffixKind | string, opts?: SuffixOptions): string;
export declare function numwords(n: number | string): string;

export declare function tokenize(s: string): Token[];
export declare function stem(word: string): string;
export declare function deasciify(s: string): string;

export declare function searchKey(token: string): string;
export declare function stemF5(token: string): string;
export declare function searchTokens(text: string): SearchToken[];
export declare function meilisearchPreset(): MeilisearchPreset;

export declare function exceptions(): Record<string, unknown>;
export declare function loadExceptions(overrides?: Record<string, unknown>): Record<string, unknown>;
export declare function abbreviations(): Record<string, string | { reading: string; suffix?: string }>;
export declare function letters(): Record<string, string>;
export declare function stopwords(): string[];
export declare function dataManifest(): DataManifest;
export declare function dataPath(): string;
