#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
assets=(
  showcase/index.html showcase/styles.css showcase/data.js showcase/shared.js showcase/app.js
  showcase/explorer/index.html showcase/explorer/styles.css showcase/explorer/explorer.js
  showcase/copilot/index.html showcase/copilot/styles.css showcase/copilot/app.js showcase/copilot/data.js
  showcase/copilot/audit-data.js showcase/copilot/audit-engine.js
  showcase/copilot/motion.css showcase/copilot/brand/tokens.css showcase/copilot/brand/brand.css
  showcase/copilot/brand/index.html showcase/copilot/brand/landscape.svg showcase/copilot/brand/logo.svg
  showcase/copilot/brand/figtree-latin.woff2 showcase/copilot/brand/OFL.txt
)
for asset in "${assets[@]}"; do
  if [[ -L "$asset" || ! -f "$asset" ]]; then
    echo "Expected regular showcase asset: $asset" >&2
    exit 1
  fi
done

mkdir -p build
staging=$(mktemp -d "$PWD/build/pages.XXXXXX")
mkdir -p "$staging/showcase/explorer" "$staging/showcase/copilot/brand"
for asset in "${assets[@]}"; do
  cp "$asset" "$staging/$asset"
done
cp LICENSE "$staging/LICENSE"
touch "$staging/.nojekyll"

sed -E \
  -e 's@(href|src)="(\./)?(brand/[^"]+|[^"/:]+\.(js|css))"@\1="showcase/copilot/\3"@g' \
  -e 's@href="../explorer/index.html"@href="showcase/explorer/index.html"@g' \
  showcase/copilot/index.html > "$staging/index.html"

printf '%s\n' "$staging"
