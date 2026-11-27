#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 Lightsail server. Run on the server as root:
#   sudo bash server-setup.sh
# Installs Caddy (web server with automatic HTTPS) and uv (Python), creates the
# unprivileged "marketplace" user that runs the app, and adds swap space.
set -euo pipefail

apt-get update
apt-get install -y debian-keyring debian-archive-keyring apt-transport-https curl gnupg rsync

# Caddy, from its official package repository.
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
    | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
    -o /etc/apt/sources.list.d/caddy-stable.list
  apt-get update
  apt-get install -y caddy
fi

# The app runs as this user, not as root.
id marketplace >/dev/null 2>&1 || useradd --system --create-home --shell /bin/bash marketplace
mkdir -p /srv/marketplace/backend /srv/marketplace/frontend
chown -R marketplace:marketplace /srv/marketplace

# uv installs the Python version the backend needs (3.13) and its packages.
sudo -u marketplace bash -c 'command -v ~/.local/bin/uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh'

# 1 GB of swap, so installing packages or a busy moment cannot run the 1 GB server out of memory.
if [ ! -f /swapfile ]; then
  fallocate -l 1G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "Server ready. Next: create /srv/marketplace/backend/.env, then run deploy/deploy.sh from your computer."
