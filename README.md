# FitTrack Pro

[![CI](https://github.com/s-youssefelsaid/FitTrack-Pro--/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/s-youssefelsaid/FitTrack-Pro--/actions/workflows/ci.yml) · [Run the demo](#run-the-demo) · [Source](src/app) · [Tests](tests) · [Deployment](deployment)

FitTrack Pro brings workouts, nutrition and weight into one timeline. Compare training minutes, calorie intake and weight over the same month, then open any day to see the meals and exercises behind the numbers.

![A month of workout minutes, calories against a target and weight changes in the demo account](docs/preview/trends.png)

## Try a training week

1. **Log a routine.** Pick a [saved workout](docs/preview/routines.png) and record your exercises. Share it with another member or make a private copy of a routine they shared with you.
2. **Check your progress.** Review [personal records](docs/preview/records.png), compare workout streaks and set a [water target](docs/preview/water.png). Smart Coach explains each suggestion and lets you dismiss it for 14 days.
3. **Review the month.** Open [Reports](docs/preview/reports.png) and select the last 30 days. Check estimated calories burned and weight change. Export workouts, meals, water or weight as CSV from your profile.

[![Daily summary and coaching suggestions from the seeded dashboard](docs/preview/dashboard.png)](docs/preview/dashboard.png)

## Run the demo

```sh
git clone https://github.com/s-youssefelsaid/FitTrack-Pro--.git fittrack-pro
cd fittrack-pro
```

**Docker Compose** · Run in a POSIX shell with Docker and Python installed.

```sh
export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
docker compose -f deployment/compose.yaml up --build
```

Open [127.0.0.1:8000](http://127.0.0.1:8000). The container seeds sample data and saves it in a named volume. Sign in with `mona@example.com` or `omar@example.com` and the sample password `Fittrack123`. Use both accounts to try sharing. Keep the demo local.

**Python 3.12** · On Windows, launch [start.bat](start.bat). On macOS or Linux, run the commands below and open [127.0.0.1:5000](http://127.0.0.1:5000).

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m database.seed
python run.py
```

## How the numbers work

- **Daily averages** count days with meal entries. Missing data does not imply zero calories.
- **Workout estimates** use activity intensity, duration and the latest weight on or before each workout. Reports flag workouts without enough data to produce an estimate.
- **Personal records** group exercises by name regardless of case. The [insight service](src/app/services/insight_service.py) compares resistance, repetitions and training volume.
- **Smart Coach** applies [four rules](src/app/services/coach_service.py) to logged activity. Recommendations and estimates are for personal tracking.

## Architecture

A [Flask application factory](src/app/__init__.py) creates separate development, testing and production configurations.

| Layer | Implementation |
| --- | --- |
| [Controllers](src/app/controllers) | Flask Blueprints for accounts, goals, tracking, planning and insights |
| [Services](src/app/services) | Validation, sharing rules, progress and analytics |
| [Repositories](src/app/repositories) and [models](src/app/models) | SQLAlchemy queries, ownership checks and transactions |
| [Views](src/app/views) | Jinja templates, responsive CSS and locally bundled Chart.js |
| [Database](database) | SQLite demo data and schema references for SQLite and PostgreSQL |

## Verification

The suite includes **183 tests**, with 45 HTTP integration cases. Tests exercise account isolation, sharing, calculation accuracy, persistence and rollback. After installing the development requirements, run the same coverage check as CI.

```sh
python -m pytest -q --cov=src/app/controllers --cov=src/app/repositories --cov-fail-under=80
```

[GitHub Actions](https://github.com/s-youssefelsaid/FitTrack-Pro--/actions) checks the 80% coverage threshold for controllers and repositories, builds the image and verifies a demo login. The [responsive checks](scripts/nfr05_responsive.py) exercise twelve pages at 360, 768 and 1366 pixels in Chrome, Firefox and Edge. Download the screenshots and results from a completed workflow run.

## Project history

Built by [Youssef Hassan Elsaid](https://github.com/s-youssefelsaid) and [Ali Elwakeel](https://github.com/s-alielwakeel-bot) for CSAI 203, Introduction to Software Engineering, at Zewail City.

[Requirements](docs/Phase-2/Phase2.pdf) · [System design](docs/Phase-3/Phase3.pdf) · [Prototype report](docs/Phase-4/FitTrack_Pro_Phase4_Report.pdf) · [Final report](docs/Phase-5/FinalReport.pdf)

[Version 2 requirements](docs/v2/SRS-v2.pdf) · [Version 2 design and sequence diagrams](docs/v2/Design-v2.pdf) · [Feature tests](tests/test_req_evolution.py)

The Phase 2–5 reports describe the [original 24-feature release](https://github.com/s-youssefelsaid/FitTrack-Pro--/tree/1deb59689876dcb63d7592b77ab402d187cce917). The extended version adds hydration tracking, CSV exports, personal records, workout streaks and account deletion. The Python application now lives in `src/app`.
