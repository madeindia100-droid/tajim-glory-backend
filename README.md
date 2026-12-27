# TAJIM GLORY Backend Starter

A starter API for guild records, applications, member/player identifiers, activity logs,
notifications, and 1–4 slot squad configuration.

## Run locally
1. Install Python 3.11+.
2. `python -m venv .venv`
3. Activate the environment.
4. `pip install -r requirements.txt`
5. Set `ADMIN_KEY` to a long random secret and set `CORS_ORIGINS`.
6. `uvicorn app.main:app --reload`

Open `http://localhost:8000/docs` for interactive API documentation.

## Docker
Set a strong `ADMIN_KEY` in `docker-compose.yml`, then run `docker compose up --build`.

## Important scope and production requirements
- This is a functional starter backend, not a deployed cloud service.
- SQLite is used for a simple demo. Move to managed PostgreSQL before public launch.
- Configure HTTPS, secret management, backups, rate limiting, monitoring, and email/OTP verification.
- Payment handling is not implemented; integrate a legitimate payment provider and verify webhooks server-side.
- Player statistics and in-game guild/member actions require an official/authorized Free Fire data/API integration. No unofficial game login, credential collection, game-client automation, or anti-cheat bypass is included.
- The squad endpoint stores a 1–4 slot configuration only; it does not create or operate game bots.
- Admin endpoints use `X-Admin-Key`; replace this with role-based admin accounts before production.
