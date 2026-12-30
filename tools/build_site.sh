#!/usr/bin/env bash
# Bundles packages/js for the browser into site/trkit.js.
set -euo pipefail
cd "$(dirname "$0")/.."
stub="$(mktemp -d)/path.cjs"
echo "module.exports = { join: (...parts) => parts.join('/') };" > "$stub"
command -v cygpath > /dev/null && stub="$(cygpath -m "$stub")"
npx --yes esbuild@0.25.0 packages/js/src/index.cjs \
  --bundle --minify --charset=utf8 --platform=browser --format=iife --global-name=trkit \
  --alias:node:path="$stub" \
  --define:process.versions.unicode='"16.0.0"' --define:process.versions=true --define:__dirname='"."' \
  --outfile=site/trkit.js
{
  echo "trkit: Apache-2.0, https://github.com/akiciemir/trkit/blob/main/LICENSE.md"
  printf '\n--- Snowball Turkish stemmer ---\n\n'
  cat packages/js/src/snowball/COPYING
  printf '\n--- Deasciifier data ---\n\n'
  cat packages/js/LICENSE-deasciify.txt
} > site/licenses.txt
