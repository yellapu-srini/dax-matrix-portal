# matrix-portal-web

Next.js 14 frontend for the MATRIX portal. See `../REQUIREMENTS.md`.

## Dev

```bash
pnpm install
pnpm dev            # http://localhost:3000
```

The API base URL is read from `NEXT_PUBLIC_API_BASE_URL` (default
`http://localhost:8080`).

The dev auth token is a stub bearer value of the form
`dev-<tenant>-<user>` — set it as `NEXT_PUBLIC_DEV_AUTH_TOKEN` during M0
until Google SSO lands in M1.
