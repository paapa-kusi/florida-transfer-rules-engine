#!/usr/bin/env bash
# Stage the static auditor for Pages. Packaging only; publishing needs explicit approval (see verify.yml).
set -euo pipefail

cd "$(dirname "$0")/../.."
mkdir -p build
staging=$(mktemp -d "$PWD/build/pages.XXXXXX")
mkdir -p "$staging/audit"
cp -R audit/index.html audit/styles.css audit/app.js audit/engine.js audit/ask.js audit/brand audit/data "$staging/audit/"
cp LICENSE "$staging/LICENSE"
touch "$staging/.nojekyll"
cat > "$staging/index.html" <<'HTML'
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=audit/index.html">
<title>Florida Transfer Pathway Auditor</title>
<p><a href="audit/index.html">Open the Florida Transfer Pathway Auditor</a></p>
</html>
HTML
printf '%s\n' "$staging"
