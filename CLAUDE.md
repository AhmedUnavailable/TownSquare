# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

TownSquare is a hyperlocal community reporting app. Citizens post updates/issues tied to a geolocation; an LLM classifies each post; public servants triage issues (reply → `Acknowledged`, resolve → `Resolved`). It is an npm workspaces monorepo with `backend/` (Express 5 + Mongoose, CommonJS) and `frontend/` (React 19 + Vite + Tailwind v4, ESM).

`backend-py/` is a FastAPI + Beanie port of the Express backend (not an npm workspace). It is meant to replace `backend/`, which is still what's deployed. The two must stay **behaviour-identical** (same routes, status codes, `{"error": ...}` bodies, JSON shape with `_id`) and share the same MongoDB data, bcrypt hashes and JWTs. When changing the API, change both until the cutover.

## Commands

Run from the repo root (`npm install` once at the root installs both workspaces):

- `npm run dev:backend` — backend with nodemon (needs `backend/.env`, see `backend/.env.example`)
- `npm run dev:frontend` — Vite dev server (needs `frontend/.env` with `VITE_API`, see `frontend/.env.example`)
- `npm test` — backend Jest suite (uses `mongodb-memory-server`; no real MongoDB or Groq key needed)
- `npm run lint` — ESLint on the frontend (there is no backend linter)
- `npm run build` — production build of the frontend

Run a single test: `npm test --workspace backend -- -t "registers a new user"` (or `cd backend && npx jest -t "<name>"`).

Python backend (`cd backend-py`; dependencies are in `pyproject.toml`, using `uv` or a `.venv` with pip):

- `uv sync` (or `python3 -m venv .venv && .venv/bin/pip install -e . pytest pytest-asyncio httpx pymongo-inmemory`)
- `uv run fastapi dev app/main.py --port 5000` — dev server on the same port as Express (needs `backend-py/.env`, same keys as `backend/.env.example`)
- `uv run pytest` — tests; single test: `uv run pytest -k test_create_post_ok`. The first run downloads a MongoDB 8.0 binary through `pymongo-inmemory` (see `tests/conftest.py`), or set `TEST_MONGO_URI` to use an existing server.

## Architecture

**Backend (`backend/index.js`)** — the entire API is in this one file: auth middleware, routes, Groq client, and Mongo connection. It exports `app` and only calls `listen()` when run directly (`require.main === module`), and skips `mongoose.connect` when `NODE_ENV=test`, so tests can import the app and connect to an in-memory Mongo themselves.

- Auth: JWT (`Authorization: Bearer <token>`, 7d expiry) with payload `{ id, role, name }`. `auth` verifies it; `servantOnly` requires `role === 'public_servant'`. Users self-select their role at registration.
- Posts: `POST /api/posts` sends content to Groq (`qwen/qwen3-32b`, JSON mode) to derive `postType` (`Update`/`Issue`) and `priority`; on any AI failure it silently falls back to `Update`/`Low`. `GET /api/posts?lat=&lng=&radius=` (km, default 5) is public and uses a `$near` query on the `2dsphere` index; without lat/lng it returns the latest 50.
- Servant routes under `/api/servant/issues` operate only on `postType: 'Issue'` posts.
- Models in `backend/models/`. GeoJSON coordinates are stored **`[lng, lat]`** — the API accepts `lat`/`lng` separately and swaps them.

**Frontend (`frontend/src`)** — no router. `App.jsx` picks the screen from auth state: no user → `AuthPage`, `public_servant` → `ServantDashboard`, otherwise → `Feed`. `context/AuthContext.jsx` owns the token/user (persisted in `localStorage` as `ts_token`/`ts_user`) and exports `API` (from `import.meta.env.VITE_API`), which every component prefixes onto `fetch` calls.

**Tests (`backend/__tests__/api.test.js`)** — `groq-sdk` is mocked with `jest.mock` to always return `{ postType: 'Issue', priority: 'High' }`, and env vars are set before `require('../index')`. Collections are wiped in `beforeEach`.

**Python backend (`backend-py/app`)** — same API, split into `routes/{auth,posts,servant}.py`. Things that keep it compatible with Express:
- `models.py`: Beanie collections are named `users`/`townposts` (Mongoose's pluralised names), fields stay camelCase, and responses go through `to_json()`, which uses `by_alias` so `_id` is returned.
- `main.py`: exception handlers return `{"error": detail}` and turn validation errors into 400 (not 422). Request bodies use `Any`-typed optional fields so handlers can do Express-style required-field checks.
- `auth.py`: custom bearer dependency (`No token`/`Invalid token` → 401), PyJWT HS256, bcrypt cost 10.
- `classifier.py`: classification sits behind the `PostClassifier` protocol, provided by the `get_classifier` dependency (`GroqClassifier` today). Swap the implementation there, e.g. for a local NLP model, without touching routes. Tests override the dependency with a stub.

## Deployment

Deployed on Vercel using `experimentalServices` (`vercel.json`): frontend served at `/`, backend at the `/_/backend` route prefix — so in production `VITE_API` must point at that prefix rather than `localhost:5000`. Backend env vars: `MONGO_URI`, `JWT_SECRET`, `GROQ_API_KEY`, `PORT`. The `Dockerfile`s in both packages are currently empty. `vercel.json` does not include `backend-py/` yet; switching Vercel over is a separate cutover step.
