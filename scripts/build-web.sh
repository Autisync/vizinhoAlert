#!/usr/bin/env bash
# Builds the web app served at https://vizinhoalert.eu/app into backend/webapp.
# The result is committed, so the server never has to build it. Run after changing the app.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
CI=1 VIZINHO_WEB_BUILD=1 EXPO_PUBLIC_API_BASE_URL=/api/v1 npx expo export --platform web --output-dir "$out/web" ${CLEAR:+--clear}
python3 scripts/source-hash.py > "$out/web/SOURCE"
rm -f "$out/web/metadata.json"
rm -rf backend/webapp
mv "$out/web" backend/webapp
chmod -R a+rX backend/webapp
du -sh backend/webapp
