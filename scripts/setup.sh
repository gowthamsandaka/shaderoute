#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker >/dev/null
docker info >/dev/null
docker compose version
if [[ ! -e .env ]]; then
  umask 077
  {
    printf 'POSTGRES_DB=shaderoute\nPOSTGRES_USER=shaderoute_admin\n'
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'GRAFANA_DB_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'GRAFANA_ADMIN_USER=admin\nGRAFANA_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'GRAFANA_PORT=3300\nPOSTGRES_PORT=5432\n'
    printf 'GCLOUD_HOSTED_GRAFANA_ID=1443997\nGCLOUD_PDC_CLUSTER=prod-ap-south-1\nGCLOUD_PDC_SIGNING_TOKEN=\n'
  } > .env
fi
chmod 600 .env
chmod 755 db/init/000_reader.sh
chmod 644 db/init/001_schema.sql
chmod -R a+rX grafana
mkdir -p docs/screenshots
docker compose up -d --build
address="$(docker compose port grafana 3000)"
printf '\nLocal: http://localhost:%s/d/shaderoute-main\nCloud data requires an authorized PDC connection; see README.md.\n' "${address##*:}"
