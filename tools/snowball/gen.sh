#!/usr/bin/env bash
# Builds the Snowball 3.2.0 compiler and generates the Turkish stemmer for 6 languages.
set -euo pipefail
S="${SNOWBALL_DIR:?set SNOWBALL_DIR to a snowball v3.2.0 checkout parent}"
cd "$S/src"
gcc -O2 -Iinclude -o snowball.exe compiler/*.c
mkdir -p "$S/out"
./snowball.exe algorithms/turkish.sbl -u -py -o "$S/out/turkish_stemmer"
./snowball.exe algorithms/turkish.sbl -u -go -o "$S/out/turkish_stemmer" -P trkit -gor github.com/akiciemir/trkit/packages/go/internal/snowball
./snowball.exe algorithms/turkish.sbl -u -js -o "$S/out/turkish-stemmer"
./snowball.exe algorithms/turkish.sbl -u -php -o "$S/out/TurkishStemmer"
./snowball.exe algorithms/turkish.sbl -u -java -n TurkishStemmer -p org.tartarus.snowball.SnowballStemmer -o "$S/out/TurkishStemmer"
./snowball.exe algorithms/turkish.sbl -rust -o "$S/out/turkish_stemmer"
sed -i "s/^use snowball::/use super::/" "$S/out/turkish_stemmer.rs"
ls -la "$S/out"
