# matrix-portal

SaaS control-plane for **MATRIX — powered by DAX Studio**. Owns tenancy,
subscriptions, auth, per-user model preferences, the approval-gate inbox,
and the app catalogue. Treats the sibling `../matrix` repo as an upstream
SDLC engine and calls its gateway to run the 11-agent pipeline.

## Layout

```
matrix-portal/
├── api/     FastAPI backend (Python 3.12, uv workspace)
├── web/     Next.js 14 frontend (App Router, TS, Tailwind)
└── REQUIREMENTS.md
```

See [REQUIREMENTS.md](REQUIREMENTS.md) for scope, non-goals, and the v1
milestone plan.

## Run locally

Two processes in two terminals.

```bash
# one-time
make install                       # uv sync + npm install
cp api/.env.example api/.env       # defaults are fine for local dev
cp web/.env.example web/.env.local
```

```bash
# terminal 1 — API on :8080
make api
```

```bash
# terminal 2 — Web on :3000
make web
```

Open **http://localhost:3000/login**, enter any email, and watch terminal 1
for the magic-link URL:

```
[DEV] magic link for you@example.com -> http://localhost:8080/api/auth/verify?token=...
```

Paste that URL into your browser. The API sets an httpOnly session cookie
and redirects to `http://localhost:3000/`.

## Other commands

```bash
make test     # pytest api/tests
make lint     # ruff + tsc --noEmit
```

### Dev-auth shortcut

Set `MATRIX_PORTAL_ALLOW_DEV_AUTH=true` in `api/.env` to skip the magic
link and authenticate with `Authorization: Bearer dev-<tenant>-<user>`.
Useful for curl; not used by the web UI.
