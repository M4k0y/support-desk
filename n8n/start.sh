#!/bin/sh
# Imports the workflow and starts a local n8n. Data stays in ../.n8n (not shared).
set -e
cd "$(dirname "$0")/.."
export N8N_USER_FOLDER="$PWD/.n8n/v2" N8N_LISTEN_ADDRESS=127.0.0.1 WEBHOOK_URL=http://127.0.0.1:5678/
# n8n 2 needs Node 24; this fetches both without changing the system Node.
n8n() { npx -y -p node@24 -p n8n@2 n8n "$@"; }
# Keep old runs, so they can still be reviewed weeks later.
export EXECUTIONS_DATA_PRUNE=false
export N8N_DIAGNOSTICS_ENABLED=false N8N_VERSION_NOTIFICATIONS_ENABLED=false N8N_TEMPLATES_ENABLED=false
# Webhook secret: SD_WEBHOOK_TOKEN, or a random one kept in .n8n (never committed).
mkdir -p .n8n
umask 077
[ -f .n8n/webhook-token ] || openssl rand -hex 24 > .n8n/webhook-token
[ -z "$SD_WEBHOOK_TOKEN" ] || printf '%s\n' "$SD_WEBHOOK_TOKEN" > .n8n/webhook-token
cred=.n8n/credential.json
trap 'rm -f "$cred"' EXIT
printf '[{"id":"supportdeskauth1","name":"Support Desk webhook","type":"httpHeaderAuth","data":{"name":"X-Webhook-Token","value":"%s"}}]' "$(cat .n8n/webhook-token)" > "$cred"
n8n import:credentials --input="$cred"
rm -f "$cred"
n8n import:workflow --input=n8n/support-desk.json
n8n publish:workflow --id=supportdesk00001
exec npx -y -p node@24 -p n8n@2 n8n start
