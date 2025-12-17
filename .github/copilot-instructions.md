<!-- .github/copilot-instructions.md for DOCSMANGMENT -->
# Quick instructions for AI coding agents

This repository is a small Flask monolith for a document management system (Yongtai Docs). Below are concise, project-specific facts an AI agent should know to be productive immediately.

- **Big picture:** Single-process Flask app (`app.py`) serves web routes and renders templates from `templates/` with static assets in `static/`. Database access is encapsulated in the `db` package (`db/db_connection.py`) which exposes a `DatabaseConnection` class and helper functions in `db/__init__.py`.

<!-- .github/copilot-instructions.md for DOCSMANGMENT (updated) -->
# Quick instructions for AI coding agents

This repo is a small Flask monolith (Yongtai Docs) — single process app with server-rendered templates.

- **Big picture:** `app.py` is the web app (routes, auth, CRUD, annotations, search). Templates live in `templates/`; static assets in `static/`. Database logic is in the `db/` package (`db/db_connection.py`, `db/__init__.py`).

- **Key files:**
  - `app.py` — main Flask routes and session usage (checks `session['user_id']`, `username`, `role`).
  - `db/db_connection.py` — creates MySQL connection pool with `mysql.connector`, provides `execute_query`, `insert_document`, `update_document`, `fetch_document` helpers. See [db/db_connection.py](db/db_connection.py#L1-L200).
  - `templates/document_detail.html` — document detail, annotations UI and history view; contains the frontend sections frequently edited.
  - `tools/test_request_demo.py` — integration-style script using `app.test_client()` that WILL write to the configured DB.

- **DB & environment specifics (important):**
  - Default DB credentials are hardcoded in `db/db_connection.py` (host `localhost`, user `root`, password `13374285`, database `yongtai_docs`). Change before running tests or CI.
  - `execute_query(query, params=None, commit=False)` returns rows as a `list[dict]` when `commit=False`; `commit=True` performs commit and returns `None`.
  - `insert_document` returns `lastrowid`.

- **Project conventions and gotchas:**
  - Prefer calling DB helpers in `db/` instead of inlining SQL in `app.py`.
  - DB helpers expect parameter tuples and return lists of dicts (e.g. `r = db.execute_query(sql, (id,)); r[0]['field']`).
  - `update_document` sets `@current_user_id` on the DB connection and tries to create a trigger `trg_document_after_update`; trigger creation may fail due to permissions — handle and continue.
  - Some templates and handlers use inconsistent annotation keys (`note_content` vs `note_id`) — follow existing helper names in `db/` when possible.

- **Common developer flows:**
  - Run app locally: `python -u app.py` (debug mode enabled in current code). Visit `http://127.0.0.1:5000`.
  - Run integration demo (will mutate DB):

```bash
python -u tools/test_request_demo.py
```

  - Use `tools/test_request.py` to render templates (useful to catch Jinja/template errors without running the full app).

- **Where to look when changing behavior:**
  - Routes & handlers: `app.py`.
  - DB helpers & schemas: `db/db_connection.py`, SQL files in `sql/`.
  - Templates that are commonly edited: `templates/document_detail.html`, `templates/add_document.html`, `templates/edit_document.html`.

- **Quick safe edits an agent can do:**
  - Replace hardcoded DB creds with environment variables in `db/db_connection.py`.
  - Add simple input validation in `app.py` routes to guard conversions (e.g. int casting) before using DB helpers.
  - Remove/adjust UI blocks in templates (e.g. the progress block in `templates/document_detail.html`) — these are static HTML snippets.

If any detail here is unclear or you want the guide in Chinese, tell me which parts to expand or translate.
