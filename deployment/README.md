# Deployment and run instructions

## Local Python

From the repository root (`Introduction-to-Software-Engineering`):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python src/app.py
```

Open `http://127.0.0.1:5000`. The SQLite database (`database/planner.db`) is created and seeded on first startup. Delete it only if you want to reset to the initial seed state.

## Docker

```bash
docker build -t csai203-planner .
docker run --rm -p 5000:5000 -e SECRET_KEY='replace-this-secret' -v planner-data:/app/database csai203-planner
```

See `.env.example` for supported environment variables (`SECRET_KEY`, `PORT`).

## Sample accounts

- Student: `student@test.com` / `Student123`
- Admin: `admin@test.com` / `Admin123`
