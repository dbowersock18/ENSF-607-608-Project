#!/usr/bin/env bash
# Deploy the current code to the Lightsail server. Run from the repository root:
#   deploy/deploy.sh
# Builds the frontend, uploads the frontend, backend and server config, installs Python
# packages and restarts the API and worker. The server's backend/.env is never touched.
set -euo pipefail

HOST="${DEPLOY_HOST:-market.tanwafx.com}"
KEY="${DEPLOY_KEY:-$HOME/.ssh/marketplace-lightsail}"
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=accept-new)

cd "$(dirname "$0")/.."

echo "==> Building the frontend (API calls go to the same address as the site)"
(cd frontend && VITE_API_URL= npx vite build)

echo "==> Uploading to $HOST"
ssh "${SSH_OPTS[@]}" "ubuntu@$HOST" 'mkdir -p /tmp/marketplace/frontend /tmp/marketplace/backend /tmp/marketplace/deploy'
rsync -az --delete -e "ssh ${SSH_OPTS[*]}" frontend/dist/ "ubuntu@$HOST:/tmp/marketplace/frontend/"
rsync -az --delete -e "ssh ${SSH_OPTS[*]}" \
  --exclude .venv --exclude .env --exclude __pycache__ --exclude .pytest_cache --exclude tests \
  backend/ "ubuntu@$HOST:/tmp/marketplace/backend/"
rsync -az --delete -e "ssh ${SSH_OPTS[*]}" deploy/ "ubuntu@$HOST:/tmp/marketplace/deploy/"

echo "==> Installing and restarting"
ssh "${SSH_OPTS[@]}" "ubuntu@$HOST" 'sudo bash -s' <<'REMOTE'
set -euo pipefail
rsync -a --delete --exclude .venv --exclude .env /tmp/marketplace/backend/ /srv/marketplace/backend/
rsync -a --delete /tmp/marketplace/frontend/ /srv/marketplace/frontend/
chown -R marketplace:marketplace /srv/marketplace

test -f /srv/marketplace/backend/.env || { echo "Missing /srv/marketplace/backend/.env" >&2; exit 1; }
sudo -u marketplace bash -c 'cd /srv/marketplace/backend && ~/.local/bin/uv sync --frozen --no-dev'

install -m 644 /tmp/marketplace/deploy/Caddyfile /etc/caddy/Caddyfile
install -m 644 /tmp/marketplace/deploy/marketplace-api.service /etc/systemd/system/
install -m 644 /tmp/marketplace/deploy/marketplace-worker.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --quiet marketplace-api marketplace-worker
systemctl restart marketplace-api marketplace-worker
systemctl reload caddy || systemctl restart caddy

sleep 3
systemctl --no-pager --lines=0 status marketplace-api marketplace-worker caddy | grep -E "●|Active:"
REMOTE

echo "==> Done: https://$HOST"
