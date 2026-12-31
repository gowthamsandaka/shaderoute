#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
cd tests/browser
npm ci
npm run build
version="$(node -p 'require("playwright/package.json").version')"
image="mcr.microsoft.com/playwright:v${version}-noble"
docker pull "$image"
cd "$root"
id="$(docker compose ps -q grafana)"
if [[ -z "$id" ]]; then
  echo "Start the project Grafana before browser validation" >&2
  exit 1
fi
network="$(docker inspect -f '{{range $key, $value := .NetworkSettings.Networks}}{{$key}}{{end}}' "$id")"
docker run --rm --shm-size=512m --user "$(id -u):$(id -g)" \
  --network "$network" -e GRAFANA_TEST_URL=http://grafana:3000 \
  -v "$root:/work" -w /work/tests/browser "$image" npm test
