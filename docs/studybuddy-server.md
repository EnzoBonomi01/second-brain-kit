# StudyBuddy server (your own server, with buttons)

[Português](studybuddy-server.pt-BR.md)

The same daily email as [lite mode](studybuddy-lite.md), plus three buttons
on every card:

- **✅ Knew it**: the interval grows 2.5× (the card comes back less often).
- **🔁 Forgot**: the interval resets to 1 day.
- **🚫 Stop**: one last showing in 30 days, then the card is retired.

No click means 1.5×. The last click wins, so you can change your mind.

## What you need

- A small Linux server with Docker and Docker Compose (any VPS; 512 MB of RAM
  is plenty).
- A domain or subdomain pointing at it (an A record, e.g.
  `study.example.com`). Caddy gets the HTTPS certificate automatically.
  Ports 80 and 443 must be reachable.
- Your vault in a **private** GitHub repo.
- SMTP credentials (see lite mode for Gmail app passwords).

## Install

On the server:

```bash
git clone https://github.com/EnzoBonomi01/second-brain-kit.git
cd second-brain-kit/studybuddy/deploy
cp .env.example .env
```

1. **Vault access, read-only.** Create a key pair just for this:

   ```bash
   mkdir -p keys data/db
   ssh-keygen -t ed25519 -N "" -f keys/vault_deploy -C studybuddy
   ssh-keyscan github.com > keys/known_hosts
   ```

   On GitHub, in your vault repo: Settings > Deploy keys > Add deploy key,
   paste `keys/vault_deploy.pub`, and leave "Allow write access" **off**.
   StudyBuddy clones with `--filter=blob:none` and checks out only
   `Recall/`: no other note is ever downloaded to the server.

2. **Settings.** Edit `.env` (every field is explained inside). Generate the
   signing key with
   `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.
   Then create `web.env` with only `SECRET_KEY` (same value),
   `PUBLIC_BASE_URL`, `TZ_NAME` and `STUDYBUDDY_LANG`. The internet-facing
   container never sees your SMTP password or the vault key.

3. **Permissions.**

   ```bash
   chmod 600 .env web.env
   sudo chown -R 10001:10001 keys data
   sudo chmod 700 keys data
   ```

4. **Start.**

   ```bash
   docker compose up -d --build
   docker compose exec scheduler python -m studybuddy sync
   docker compose exec scheduler python -m studybuddy send-test
   ```

   `send-test` sends a preview to your inbox (its buttons don't work and
   nothing is saved). The real email goes out every day at `SEND_AT`. If the
   server was down at that time, it catches up once when it comes back.

## Update

```bash
cd second-brain-kit && git pull
cd studybuddy/deploy && docker compose up -d --build
```

## Useful commands

```bash
docker compose logs -f scheduler
docker compose exec scheduler python -m studybuddy status
docker compose exec scheduler python -m studybuddy preview --out /tmp/p.html
```

## Already have a reverse proxy?

Delete the `caddy` service in `compose.yaml`, publish the web container
(`ports: ["8081:8081"]`) and point your proxy at it. Some hosting panels
connect to the port over TLS without checking the certificate; for those,
set `WEB_TLS: self-signed` on the web service and switch its healthcheck to
https.

## Security model

- The `web` container answers button clicks only. It gets the signing key and
  the database, nothing else, and is not published to the host.
- The `scheduler` container has no open port. It holds the SMTP password and
  the read-only vault key.
- Both run as an unprivileged user with a read-only filesystem and no Linux
  capabilities.
- Every recall file is validated; a bad one is skipped with an alert. Alerts
  never include file paths or card text.
- Button links are signed (HMAC) per shown card, and the app refuses to start
  with a weak `SECRET_KEY`.
