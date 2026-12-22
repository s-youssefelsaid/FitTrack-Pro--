# FitTrack Pro – Smart Health & Fitness Tracker

CSAI 203 Introduction to Software Engineering · Fall 2026 · Zewail City
Team: Youssef Hassan Elsaid (202402456) · Ali Elwakeel (202402383)

FitTrack Pro is a Flask web application for logging workouts, meals and body weight, setting goals,
following progress on a dashboard and in reports, saving and sharing workout routines, getting
rule-based Smart Coach suggestions and setting in-app reminders. All 24 functional requirements of
the SRS are implemented (Phase 5).

## Run with Docker

```bash
docker build -t fittrack-pro .
docker run -p 8000:8000 -e SECRET_KEY=change-me -v fittrack-data:/app/instance fittrack-pro
```

Open http://127.0.0.1:8000 and log in with `mona@example.com` / `Fittrack123` (demo data is seeded
on first start). The volume keeps the SQLite database between restarts.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m database.seed                                # demo data; --reset starts over
python run.py                                          # http://127.0.0.1:5000
```

On Windows you can also double-click `start.bat`.

## Tests and CI

```bash
python -m pytest -q                                    # 115 tests
python -m pytest --cov=app                             # with coverage
```

`.github/workflows/ci.yml` runs on every push and pull request: it installs the dependencies, runs
the test suite with coverage, builds the Docker image, starts a container and checks that the login
page answers and the demo user can log in.

## Configuration

Copy `.env.example` and set the variables you need:

| Variable | Default | Meaning |
|---|---|---|
| `FLASK_CONFIG` | `development` | `development`, `testing` or `production` |
| `SECRET_KEY` | dev value | required in production |
| `DATABASE_URL` | `sqlite:///instance/fittrack.db` | any SQLAlchemy URL (PostgreSQL needs `psycopg2-binary`) |
| `SESSION_COOKIE_SECURE` | `0` | set to `1` behind HTTPS |
| `PORT` | `8000` | port used by the Docker image |

Project limits (lock-out, ranges, MET table, Smart Coach thresholds) are named constants in
`app/config.py`.

## MVC structure

```
app/
├── models/          entities (13 tables)
├── repositories/    data access, every query filtered by owner
├── services/        business rules and calculations
├── controllers/     one Flask blueprint per module (thin)
└── views/           Jinja2 templates, CSS, JS (Chart.js bundled locally)
database/            schema_postgresql.sql, schema_sqlite.sql, sample_data.sql, seed.py
tests/               pytest suite (unit, route and NFR tests)
scripts/             nfr05_responsive.py (Playwright layout check)
docs/                SRS, SDD, Phase 4 report, Phase 5 final report
Dockerfile, wsgi.py, .github/workflows/ci.yml
```

## Git workflow

Each member works on a personal branch, opens a pull request into `main` with a description, and
keeps the branch after merging.
