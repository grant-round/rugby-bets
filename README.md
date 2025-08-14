# Rugby Value Finder (MVP)

Monorepo implementing the MVP described in the technical brief: SofaScore fixtures + UK odds (Sky Bet primary) → simple ELO/Poisson fair prices → value flags → one-page web UI.

## Structure

- `src/rvf/` — backend (FastAPI), models, services, workers
- `frontend/` — Vite + React UI
- `tests/` — unit tests for resolver/model/value logic
- `data/` — persisted mappings (e.g., `book_competitions.json`), cached artifacts
- `.env` — environment variables (copy `.env.example`)

## Quickstart

1) Python backend

- Create venv and install deps:
  - `python3 -m venv .venv && source .venv/bin/activate` (if available)
  - or system: `make deps` (uses `--break-system-packages`)
- Copy env:
  - `cp .env.example .env`
- Initialize DB (auto-seeded on API start too):
  - `make init`
- Run API:
  - `make api`

2) Frontend

- `cd frontend`
- `npm install`
- `npm run dev`

Then open the dev UI and it will call the API at `http://localhost:8000`.

## Workers (MVP)

- SofaScore fixtures loader (next 14 days):
  - `python -m rvf.workers.sofascore_loader`
- Sky Bet discovery (headless; writes `data/book_competitions.json`):
  - `python -m rvf.workers.skybet_discovery` (requires Playwright installed)

## Tests

- `PATH=$HOME/.local/bin:$PATH pytest -q`

## Notes

- Default DB is SQLite for local dev; set `DB_URL` to Postgres in `.env` for staging.
- Sky Bet, William Hill, Paddy Power scrapers are modular; discovery template is provided for Sky Bet.
- See inline docstrings and `tests/` for expected behavior.
