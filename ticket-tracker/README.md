# Mini Task/Ticket Tracker

A small full-stack app: **FastAPI** backend, **SQLite** storage, **Pydantic** validation,
a **Streamlit** UI, and **pytest** tests.

## Features
- `GET /health` returns `{"status": "ok"}`
- `POST /tickets` creates a ticket (HTTP 201)
- `GET /tickets` lists tickets (newest first); optional filters `?status=` and `?priority=`
- `PATCH /tickets/{id}` updates `status` and/or `priority` (404 if the ID does not exist)
- `DELETE /tickets/{id}` deletes a ticket (204, or 404 if missing)
- Validation: empty/blank title, invalid `priority` or `status` -> HTTP 422
- Streamlit UI: create tickets, filter, update status, delete, formatted `created_at`

## Project structure
```
app/schemas.py        Pydantic request/response models
app/db.py             All SQLite queries (parameterized SQL)
app/main.py           FastAPI routes
ui/streamlit_app.py   Streamlit front end (talks to the API over HTTP)
tests/test_tickets.py pytest suite (uses tmp_path, never touches tickets.db)
```

## Install
```bash
python -m venv .venv
source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
                                 # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # Windows PowerShell: copy .env.example .env
```
Requires Python 3.11+.

## Run (two terminals, activate `.venv` in both)
Terminal 1, API:
```bash
uvicorn app.main:app --reload
```
Swagger docs: http://127.0.0.1:8000/docs

Terminal 2, UI:
```bash
streamlit run ui/streamlit_app.py
```
UI: http://localhost:8501

Data is stored in `tickets.db` (path set by `DB_PATH` in `.env`) and survives restarts.

## Run tests
```bash
pytest -v
```
Expected: **12 passed**.

## Design notes
- SQL lives only in `db.py`; routes and UI never write SQL.
- All queries use `?` placeholders, so user input is never concatenated into SQL.
- `update_ticket()` returns `None` for a missing ID; the route turns that into a 404.
- A PATCH with an empty body is rejected with 422 because it would change nothing.
- Tests build the app with `create_app(db_path=tmp_path / ...)`, so each test gets a fresh temp database.
