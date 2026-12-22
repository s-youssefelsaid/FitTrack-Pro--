# Local deployment

Run these commands from the project root with Docker Compose v2 and Python in a POSIX shell.

```sh
export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
docker compose -f deployment/compose.yaml up --build -d
docker compose -f deployment/compose.yaml ps
```

Open [the demo](http://127.0.0.1:8000) and use the [sample accounts](../README.md#run-the-demo). On startup, the container creates tables, seeds sample data and starts Gunicorn. The named volume preserves data when you stop the service.

```sh
docker compose -f deployment/compose.yaml logs fittrack
docker compose -f deployment/compose.yaml down
```

## Configuration

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Private signing key for sessions. Required in production mode. |
| `FLASK_CONFIG` | Development, testing or production. Docker uses production. |
| `SESSION_COOKIE_SECURE` | Set to 1 behind HTTPS. Keep 0 for local HTTP. |
| `DATABASE_URL` | SQLAlchemy connection string. SQLite defaults to `instance/fittrack.db`. |
| `PORT` | Local Python defaults to 5000. The container listens on 8000. |

Set variables in the shell using the [environment template](../.env.example) as a reference. Running PostgreSQL requires a separate server and driver.

The demo binds to localhost and includes known sample credentials. Before making a service public, remove automatic demo seeding, start with a fresh database, configure TLS and secure cookies, protect the signing key and test backups.
