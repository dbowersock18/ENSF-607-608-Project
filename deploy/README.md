# Deployment: AWS Lightsail

The app runs online at **https://market.tanwafx.com** on one AWS Lightsail server.

```
Browser ──HTTPS──▶ Lightsail server (ca-central-1, Ubuntu 24.04, 1 GB, static IP 3.98.5.187)
                     Caddy  ├─ /api/*, /docs → FastAPI (marketplace-api service, port 8000)
                            └─ everything else → Vue app (built files in /srv/marketplace/frontend)
                     marketplace-worker service → RabbitMQ consumers + timed checks
                           │
                           ├──▶ Aiven MySQL (shared dev database, defaultdb)
                           └──▶ CloudAMQP RabbitMQ (dev instance)
```

| Piece | Where |
| --- | --- |
| Server | Lightsail instance `marketplace` (plan `micro_3_0`, about $7/month) in `ca-central-1` |
| Address | Static IP `marketplace-ip` = 3.98.5.187; Route 53 `A` record `market.tanwafx.com` |
| HTTPS | Caddy gets and renews the certificate automatically |
| App code | `/srv/marketplace/backend` and `/srv/marketplace/frontend`, run as user `marketplace` |
| Settings | `/srv/marketplace/backend/.env` (database and RabbitMQ URLs, JWT secret, `CORS_ORIGINS`). Not in Git and never overwritten by deploys |
| SSH key | `~/.ssh/marketplace-lightsail` on the computer that created the server (Lightsail key pair `marketplace-key`) |

The online site uses the **shared dev database and RabbitMQ**, so it shows the same data as everyone's local setup.

## Deploy a new version

From the repository root, on the branch you want to put online:

```bash
deploy/deploy.sh
```

It builds the frontend, uploads the frontend, backend and the files in this folder, installs Python packages and restarts the services. It prints the status of the API, worker and Caddy at the end. Schema changes are not applied automatically: run new migrations on the database first (see `backend/README.md`).

Another teammate can deploy if they have the SSH key, passed with `DEPLOY_KEY=/path/to/key deploy/deploy.sh`.

## Useful commands

```bash
ssh -i ~/.ssh/marketplace-lightsail ubuntu@market.tanwafx.com      # log in to the server

sudo systemctl status marketplace-api marketplace-worker caddy     # are they running?
sudo journalctl -u marketplace-api -f                              # API logs, live
sudo journalctl -u marketplace-worker -f                           # worker logs, live
sudo systemctl restart marketplace-api marketplace-worker          # restart the app
sudo nano /srv/marketplace/backend/.env                            # change settings, then restart
```

## Files in this folder

| File | Purpose |
| --- | --- |
| `server-setup.sh` | One-time setup of a fresh server: Caddy, uv, the `marketplace` user, swap |
| `deploy.sh` | Build and deploy (run from your computer) |
| `Caddyfile` | Web server: HTTPS, `/api` to FastAPI, everything else to the Vue app |
| `marketplace-api.service`, `marketplace-worker.service` | Keep the API and worker running and start them on boot |

## Setting up a new server from scratch

1. Create a Lightsail Ubuntu 24.04 instance with a static IP and ports 22, 80 and 443 open.
2. Point the DNS name at the static IP.
3. Copy `server-setup.sh` to the server and run `sudo bash server-setup.sh`.
4. Create `/srv/marketplace/backend/.env` (owner `marketplace`, mode 600) with `DATABASE_URL`, `RABBITMQ_URL`, a new random `JWT_SECRET_KEY` and `CORS_ORIGINS=https://<your address>`.
5. Run `DEPLOY_HOST=<your address> deploy/deploy.sh`. To use a different address, also change it in `Caddyfile`.

## Turning it off

To stop paying after the course, delete in the Lightsail console (or with the AWS CLI): the instance `marketplace`, the static IP `marketplace-ip` (a static IP that is not attached to a running instance is charged) and the key pair `marketplace-key`, then delete the `market.tanwafx.com` record in Route 53.
