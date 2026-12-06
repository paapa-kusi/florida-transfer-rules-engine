#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
mkdir -p build
staging=$(mktemp -d "$PWD/build/pages.XXXXXX")
for asset in index.html styles.css data.js app.js; do
  if [[ -L "showcase/$asset" || ! -f "showcase/$asset" ]]; then
    echo "Expected regular showcase asset: $asset" >&2
    exit 1
  fi
  cp "showcase/$asset" "$staging/$asset"
done
cp LICENSE "$staging/LICENSE"
touch "$staging/.nojekyll"
printf '%s\n' "$staging"
