# Security Policy

## Reporting a vulnerability
Please **do not open a public issue** for security problems.
Report privately via GitHub: **Security → Report a vulnerability** on this repository.
You will get a reply within 7 days.

## Scope
- The web game in `web/` (runs fully client-side, no server, no accounts, no network calls)
- The Android wrapper in `android/`

## Design notes
- No secrets, API keys or credentials are stored in this repository.
- The game makes no network requests; all assets and libraries are bundled locally (`web/lib/`).
- Progress is stored only in the browser's `localStorage` on the player's device.
- Dependencies are monitored by Dependabot, and code is scanned by CodeQL on every push.
