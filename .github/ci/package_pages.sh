#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
assets=(
  showcase/index.html showcase/styles.css showcase/data.js showcase/shared.js showcase/app.js
  showcase/explorer/index.html showcase/explorer/styles.css showcase/explorer/explorer.js
  showcase/copilot/index.html showcase/copilot/styles.css showcase/copilot/app.js showcase/copilot/data.js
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

cat > "$staging/index.html" <<'HTML'
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Transfer Copilot</title>
<main>
  <h1>Transfer Copilot</h1>
  <p><a href="showcase/copilot/index.html">Explore public transfer policy evidence</a></p>
  <p><a href="showcase/explorer/index.html">Open the transfer case explorer</a></p>
  <p><a href="showcase/index.html">Open the original showcase</a></p>
</main>
</html>
HTML

printf '%s\n' "$staging"
