# Academic Courses & Schedule Planner

CSAI 203 (Introduction to Software Engineering, Fall 2026) course project built with Flask and SQLite. Students browse courses, assemble semester plans, inspect weekly timetables, and review academic records; admins maintain courses, sections, prerequisites, and semester publication.

## Team members

| Member | ID | Primary scope |
| --- | --- | --- |
| Abdelrahman Mohamed Hamed (Representative) | 202508139 | FR-01 to FR-05 (auth, profile, catalog, shared views), release coordination |
| Yousef Mohamed | 202500891 | FR-06 to FR-08, FR-12 (search, course details, semester plan, credits) |
| Hamza Yasser | 202507585 | FR-17, FR-18 (admin course and section management), environment setup |

## Local setup

Requires Python 3.11+ and `pip` (Docker is optional).

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cp .env.example .env
python src/app.py
```

Open `http://127.0.0.1:5000`. First startup creates `database/planner.db` from `database/schema.sql` and seeds sample data from `database/seed.sql`.

### Sample accounts (local evaluation only)

- Student: `student@test.com` / `Student123`
- Admin: `admin@test.com` / `Admin123`

Set a strong `SECRET_KEY` before deploying outside local testing.

## Docker

```bash
docker build -t csai203-planner .
docker run --rm -p 5000:5000 -e SECRET_KEY='replace-this-secret' -v planner-data:/app/database csai203-planner
```

The named volume persists `database/planner.db` across container restarts, and gunicorn serves `app:app` from `src/`.

## Automated tests

```bash
python -m pytest -q
```

GitHub Actions (`.github/workflows/ci.yml`) runs `pytest` and builds the Docker image on every push and pull request.

## Repository layout

- `src/models/`: SQLite query modules (`user_model.py`, `course_model.py`, `section_model.py`, `plan_model.py`)
- `src/controllers/`: Flask blueprints (`auth`, `profile`, `catalog`, `plan`, `admin`, `phase5`)
- `src/services/`: planning, GPA, conflict, prerequisite, and publication rules (`planner_service.py`)
- `src/views/` and `src/static/`: Jinja templates and CSS
- `database/`: schema, seed SQL, and database notes
- `tests/`: unit tests (`test_planner_service.py`) and Flask route smoke tests (`test_app.py`)
- `deployment/`: run and environment instructions
- `docs/`: Phase 4 report, Phase 5 final report, technical docs, and user docs

## Documents

- [SRS (Phase 2)](CSAI203_SRS_team_202508139.pdf)
- [Design Document (Phase 3)](CSAI203_Phase3_Design_Team%20d%20202508139.pdf)
- [Phase 4 Report](docs/CSAI203_Phase4_Team_202508139.pdf)
- [Final Report](docs/Final%20Report.pdf)
- [Technical Documentation](docs/Technical%20Documentation.pdf)
- [User Documentation](docs/User%20Documentation.pdf)
- [Deployment Instructions](deployment/README.md)

The standalone Phase 5 report (`docs/Final Report.pdf`) spans 7 pages including the official Zewail City cover page, testing and NFR verification, user guide, and technical reference.
