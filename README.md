# FitTrack Pro – Smart Health & Fitness Tracker

CSAI 203 Introduction to Software Engineering · Fall 2026 · Zewail City
Team: Youssef Hassan Elsaid (202402456) · Ali Elwakeel (202402383)

## Phase 4 – Working prototype

This phase implements **14 of the 24 functional requirements** (FR-01 to FR-14). The remaining 10
(FR-15 to FR-24) are planned for the final phase. The FR-by-FR trace is in
`docs/Phase-4/FitTrack_Pro_Phase4_Report.docx` (and the PDF next to it).

| Module | FRs | Status |
|---|---|---|
| Accounts & Profile | FR-01, FR-02, FR-03 | Done |
| Goals | FR-04, FR-05, FR-06 | Done |
| Workout Tracking | FR-07, FR-08, FR-09, FR-10 | Done |
| Nutrition | FR-11, FR-12, FR-13 | Done |
| Weight | FR-14 | Done |
| Dashboard & Reports | FR-15, FR-16, FR-17, FR-24 | Final phase |
| Routines & Sharing | FR-18 – FR-21 | Final phase |
| Smart Coach, Reminders | FR-22, FR-23 | Final phase |

## Tech stack (SDD 3.3)
Python 3.11+ · Flask (blueprints = controllers) · Jinja2 templates · SQLAlchemy ·
Flask-Login · Flask-WTF (CSRF) · bcrypt · Chart.js · pytest.
SQLite by default (no setup needed). For PostgreSQL, `pip install psycopg2-binary` and set
`DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/fittrack`.

## MVC structure

```
app/
├── models/          Model – entities (User, FitnessGoal, Workout, ExerciseEntry, Food, MealEntry, WeightEntry)
├── repositories/    Model – data access: the only place with database queries, always filtered by owner
├── services/        Model – business rules & calculations (validation, lock-out, goal progress, nutrition totals)
├── controllers/     Controller – one Flask blueprint per module; thin: validate → call service → pick view
└── views/
    ├── templates/   View – Jinja2 pages (no business logic)
    └── static/      View – CSS (Premium Dark theme) and small JS
database/
├── schema_postgresql.sql   DDL for PostgreSQL (generated from the models)
├── schema_sqlite.sql       DDL for SQLite
├── sample_data.sql         Sample/seed rows (output of seed.py)
├── seed.py                 Creates tables, loads the food list and two demo accounts
└── seed_data/foods.json    Internal food list (30 foods)
tests/                      pytest suite (TC-FR-01 … TC-FR-14)
```

Dependencies go one way only: View → Controller → Service → Repository → Database.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m database.seed          # optional: food list + demo data (use --reset to start over)
python run.py                    # http://127.0.0.1:5000
python -m pytest -q              # run the tests
```

Demo logins after seeding (local only): `mona@example.com` / `Fittrack123`, `omar@example.com` / `Fittrack123`.

Configuration: copy `.env.example` and export the variables you need (`SECRET_KEY`, `DATABASE_URL`,
`SESSION_COOKIE_SECURE`). Project-default thresholds (lock-out, goal limits, ranges) are named
constants in `app/config.py`.

## Git workflow
Each member works on a personal branch (`youssef/…`, `ali/…`), opens a pull request into `main`
with a description of the changes, and the branch is **kept after merging** (branch retention policy).

## Documentation
- `docs/Phase-2` – Software Requirements Specification and traceability matrix
- `docs/Phase-3` – Software Design Document, diagrams and traceability matrix
- `docs/Phase-4` – Implementation report (FR traceability, done vs. planned)
