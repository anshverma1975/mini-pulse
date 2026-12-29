# mini-pulse

This project takes the issues from a Jira project, saves them in a database and shows them on a
dashboard. You can see how much work is done, who has what, and the cost and revenue for each epic.

I used FastAPI, SQLAlchemy, Alembic and Celery for the backend, and React with TypeScript
(and Lenis for smooth scrolling) for the frontend.

## Demo

Live demo: https://mini-pulse-mauve.vercel.app/

The hosted demo only has the frontend. It shows fake data which I saved from the backend into
`frontend/public/demo/`, so it is not connected to any Jira.

To put it on Vercel, import this repo and set **Root Directory** to `frontend`.
If you want to make the fake data again, run `.venv\Scripts\python snapshot.py` inside `backend`.

## How to run it on your computer

It works with fake data, so you don't need a Jira account.

Backend (inside the `backend` folder):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\alembic upgrade head
.venv\Scripts\uvicorn app.main:app --port 8000
```

Frontend (open another terminal, inside the `frontend` folder):

```powershell
npm install
npm run dev
```

Then open http://localhost:5173 and click **Sync now**.

## Using your own Jira

1. Go to https://developer.atlassian.com/console/myapps and make an **OAuth 2.0 integration**.
2. In Permissions, add **Jira API** with the `read:jira-work` scope.
3. In Authorization, set the callback URL to `http://localhost:8000/api/auth/callback`.
4. Copy `backend/.env.example` to `backend/.env` and add your client ID and secret.
5. Restart the backend, click **Connect Jira** and then **Sync now**.

Don't commit `.env` or `pulse.db`, because the database has your tokens and issue titles in it.

## Using PostgreSQL

By default it uses SQLite. To use PostgreSQL, put the connection string in `DATABASE_URL` in
`backend/.env` and run `.venv\Scripts\alembic upgrade head`. I tried it with a free Neon database.

## Auto sync with Celery

Put your Redis URL in `REDIS_URL` (I used a free Upstash one), then run these in two terminals inside
`backend`:

```powershell
.venv\Scripts\celery -A app.worker worker --pool=solo
.venv\Scripts\celery -A app.worker beat
```

It syncs every 15 minutes.

## What is where

- `app/service.py` : logging in with Jira (OAuth) and refreshing the token
- `app/jira.py` : calling the Jira API. It goes page by page, waits if Jira says too many
  requests, and tries again if there is a server error
- `app/sync.py` : saving the issues. Old issues are deleted only after all pages are read, so a
  failed sync doesn't remove anything. It also checks the count against Jira
- `app/finance.py` : the money part
- `app/main.py` : the API. It doesn't store names, so people show as "Member 1", "Member 2"
- `app/worker.py` : syncs every 15 minutes using Celery

To run the tests: `.venv\Scripts\python -m pytest -q` inside `backend`.

## About the money numbers

The money data is **not real**. Jira doesn't have cost or revenue, so after a sync the
**Load sample finance files** button makes two fake CSV files (timesheets and invoices) in
`backend/sample_finance/`. These are added up for each epic, and the totals are checked against the
files. You can edit the files and import again to see the numbers change.
The table also shows the margin as a percentage for each epic.

If you already had a database from before the money part, run `.venv\Scripts\alembic upgrade head`.

## What is not done yet

- There are no user accounts, so only run the backend on your own computer.
- Every sync reads the whole project again.
