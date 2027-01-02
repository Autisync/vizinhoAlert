#!/usr/bin/env bash
# Builds the web app served at https://vizinhoalert.eu/app into backend/webapp.
# The result is committed, so the server never has to build it. Run after changing the app.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
CI=1 VIZINHO_WEB_BUILD=1 EXPO_PUBLIC_API_BASE_URL=/api/v1 npx expo export --platform web --output-dir "$out/web" ${CLEAR:+--clear}
# Packed once here with Brotli, which is smaller than the server's gzip.
node -e '
const fs = require("fs"), path = require("path"), zlib = require("zlib");
(function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const file = path.join(dir, name);
    if (fs.statSync(file).isDirectory()) walk(file);
    else if (/\.(js|html|css)$/.test(name) && name !== "sw.js") {
      const body = fs.readFileSync(file);
      fs.writeFileSync(file + ".br", zlib.brotliCompressSync(body, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: body.length } }));
    }
  }
})(process.argv[1]);' "$out/web"
python3 scripts/source-hash.py > "$out/web/SOURCE"
rm -f "$out/web/metadata.json"
rm -rf backend/webapp
mv "$out/web" backend/webapp
chmod -R a+rX backend/webapp
du -sh backend/webapp
