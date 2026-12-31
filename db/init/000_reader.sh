#!/bin/bash
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v reader_password="$GRAFANA_DB_PASSWORD" <<'SQL'
CREATE ROLE shaderoute_reader LOGIN PASSWORD :'reader_password';
GRANT CONNECT ON DATABASE shaderoute TO shaderoute_reader;
SQL
