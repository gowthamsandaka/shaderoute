#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
context="${1:-personal}"
if command -v gcx >/dev/null; then
  gcx_binary=gcx
elif command -v gcx.exe >/dev/null; then
  gcx_binary=gcx.exe
else
  echo "GCX is unavailable; install it in WSL or enable interoperability with the existing gcx.exe." >&2
  exit 1
fi
target="$("$gcx_binary" --context "$context" config list-contexts --jq ".contexts[] | select(.name==\"$context\") | .server")"
if [[ "$target" != '"https://gowthamb1711.grafana.net"' && "$target" != 'https://gowthamb1711.grafana.net' ]]; then
  echo "Refusing to publish: selected context is not the personal ShadeRoute stack" >&2
  exit 1
fi
"$gcx_binary" --context "$context" config check
"$gcx_binary" --context "$context" api /api/datasources/uid/shaderoute-postgres/health
"$gcx_binary" --context "$context" api /api/folders/shaderoute --jq '{uid,title}'
for file in grafana/dashboards/shaderoute-{main,health,public}.json; do
  uid="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["uid"])' "$file")"
  # No automatic replay after a failed/ambiguous write. Always reconcile by UID.
  python3 - "$file" <<'PY' | "$gcx_binary" --context "$context" api /api/dashboards/db --data @-
import json,sys
dashboard=json.load(open(sys.argv[1]))
print(json.dumps({"dashboard":dashboard,"folderUid":"shaderoute","overwrite":True}))
PY
  "$gcx_binary" --context "$context" api "/api/dashboards/uid/$uid" --jq '{uid:.dashboard.uid,title:.dashboard.title,folderUid:.meta.folderUid}'
done
