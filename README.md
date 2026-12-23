# ASTRO BOT STUDIO

A standalone, self-hosted web workspace for connecting Telegram bots, editing welcome-message and button configuration, previewing a website-side design, and exporting JSON for integration into a bot backend.

## Included

- Responsive dashboard and bot list
- Telegram `getMe` token verification
- Encrypted bot-token storage using Fernet
- Admin password login and signed session cookie
- Multiple bot records in SQLite
- Welcome-message editor (up to 4,000 characters)
- Up to 24 button labels and optional URL values
- Live browser preview with three themes
- Optional premium custom emoji ID field
- JSON configuration export and authenticated config API
- Delete bot/configuration
- Health endpoint, Dockerfile, Render blueprint, and integration example

## Important Telegram limitation

Telegram Bot API keyboard buttons do not support arbitrary CSS background colors, custom rounded corners, or website styling. The preview in this studio is a visual preview only. The saved configuration does **not** automatically change the source code or live behavior of an arbitrary bot. To apply it, that bot's backend must read the exported JSON or the authenticated configuration API and send the relevant message/keyboard using Telegram Bot API. Premium custom emoji IDs apply to supported message entities, not to keyboard button styling.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set environment variables before starting:

```bash
export ADMIN_PASSWORD='replace-with-a-long-unique-password'
export TOKEN_ENCRYPTION_KEY='paste-generated-fernet-key'
export STUDIO_SECRET='replace-with-a-long-random-secret'
export DATA_DIR='./data'
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

For PowerShell use `$env:ADMIN_PASSWORD="..."` etc. Do not use the fallback local preview secrets on a public server.

## Deploy to Render

1. Upload the project contents to a GitHub repository.
2. In Render, create a new Blueprint from that repository, or create a Python web service manually.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add a persistent disk mounted at `/var/data`.
6. Set `DATA_DIR=/var/data`.
7. Set `ADMIN_PASSWORD` to a unique strong password.
8. Generate and set `TOKEN_ENCRYPTION_KEY` with the command above.
9. Set `STUDIO_SECRET` to a long random value.
10. Deploy and open the HTTPS URL.

If deploying manually, ensure the disk is attached before first production use. Without persistent storage, local SQLite data can be lost on service replacement/redeploy. Back up the disk/database securely.

## Security notes

- Never post your bot token in a screenshot, public repository, chat, or support ticket.
- Use HTTPS only for public deployment.
- Restrict dashboard access and use a unique admin password.
- Keep `TOKEN_ENCRYPTION_KEY` and `STUDIO_SECRET` private and backed up. If the encryption key is lost, stored tokens cannot be decrypted.
- Rotate a token immediately with BotFather if it is exposed.
- The studio currently uses a single administrator password, not multi-user accounts or role-based access.
- Add rate limiting, CSRF protection, audit logs, and a production secret-management service before exposing it to untrusted users.

## API

`GET /health` — service health.

`GET /api/bot/{bot_id}/config` — returns saved configuration; requires an authenticated admin session.

`GET /bot/{bot_id}/export` — downloads JSON configuration; requires an authenticated admin session.

## Project structure

```text
ASTRO-BOT-STUDIO/
├── app/main.py
├── templates/
├── static/style.css
├── static/app.js
├── static/assets/
├── examples/
├── docs/
├── requirements.txt
├── render.yaml
├── Dockerfile
└── README.md
```
