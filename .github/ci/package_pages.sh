#!/usr/bin/env bash
# Stage the static auditor for Pages. Packaging only; publishing needs explicit approval (see verify.yml).
set -euo pipefail

cd "$(dirname "$0")/../.."
mkdir -p build
staging=$(mktemp -d "$PWD/build/pages.XXXXXX")
# the auditor is the front door: it is served from the site root
cp -R audit/index.html audit/styles.css audit/app.js audit/engine.js audit/ask.js audit/brand audit/data "$staging/"
cp LICENSE "$staging/LICENSE"
touch "$staging/.nojekyll"
printf '%s\n' "$staging"
