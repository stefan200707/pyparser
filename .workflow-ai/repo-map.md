# Repository Map — Telegram Order Parser Bot (pyparser)

Pipeline: Telegram → Parser (main.py) → SQLite (db.py) → Classifier (rules→ML) → Admin Panel (FastAPI) → ML retrain.
Python, no build system/tests/CI/lint config. No requirements.txt/pyproject.toml (deps installed manually, see readme.md).

## Directory Tree (pruned)
```
.
├── main.py                    # Telethon userbot: entry point / CLI (run: `python main.py`)
├── db.py                      # SQLite data layer (single source of truth: init_db/save/mark/get/update)
├── classifier.py               # Rule-based regex classifier
├── messages.db                 # SQLite DB (root copy — used by main.py via db.py)
├── session.session             # Telethon session file (auth state, gitignore candidate)
├── readme.md                    # Setup/usage docs (Russian)
├── CLAUDE.md                    # Repo notes for AI agents (Russian), keep updated on changes
├── ml/
│   ├── train.py                # Train TF-IDF+LogisticRegression pipeline, save model.pkl (run: `python ml/train.py`)
│   ├── predict.py              # Load model.pkl, predict(text) -> (label, confidence)
│   ├── model.pkl                # Serialized sklearn Pipeline (joblib)
│   └── __pycache__/            # compiled artifacts (accidental, ignore)
├── admin/
│   ├── app.py                   # FastAPI app: entry point for admin UI (run: `uvicorn app:app --reload` from admin/)
│   ├── messages.db               # SEPARATE DB copy (divergence risk — not same file as root messages.db)
│   ├── templates/
│   │   └── index.html            # Jinja2 template: message list + manual label form (POST /label)
│   └── __pycache__/              # compiled artifacts (accidental, ignore)
└── __pycache__/                  # compiled artifacts (accidental, ignore)
```

## Modules

- **main.py** — Telegram userbot entry point. `TelegramClient` listens `events.NewMessage` on `ALLOWED_CHATS` (hardcoded chat IDs). On message: saves via `db.save_message`, tries `classifier.classify` (rule-based, priority), else falls back to `ml.predict.predict` if confidence ≥ `ML_CONFIDENCE_THRESHOLD` (0.6). Hardcoded secrets: `api_id = 0`, `api_hash = ""` — **must be filled in before running**. `SESSION_NAME = "session"` → uses `session.session`.
- **db.py** — SQLite layer, path resolved via `BASE_DIR` (absolute, robust to CWD). Table `messages(id, chat_id, message_id, user_id, username, text, date, processed, label, created_at)`, unique on `(chat_id, message_id)`. Functions: `init_db()`, `save_message(data)`, `mark_processed(chat_id, message_id, label)`, `get_messages(limit, label=None)`, `update_label(message_id, label)`.
- **classifier.py** — `classify(text) -> list[str]`. Regex `RULES` dict for labels: `frontend`, `backend`, `design` (Russian/English keywords). Returns all matching labels; `main.py` uses first match.
- **ml/train.py** — Loads labeled rows (`processed=1 AND label IS NOT NULL`) from DB via **relative path** `"../messages.db"` (CWD-dependent — run from `ml/` dir). Requires ≥10 samples (readme says 20). Trains sklearn `Pipeline(TfidfVectorizer(ngram 1-2, max_features=5000) → LogisticRegression)`, saves to `"model.pkl"` (relative, writes into CWD).
- **ml/predict.py** — `predict(text) -> (label, confidence)`. Lazy-loads `MODEL_PATH = "ml/model.pkl"` (relative to process CWD, not to file — mismatch risk with train.py's own-dir save). `load_model()` caches in module-global `_model`.
- **admin/app.py** — FastAPI app. `sys.path.append("..")` then imports `db` from repo root. Routes: `GET /` (list messages, optional `?label=`, renders `templates/index.html`), `POST /label` (form: `message_id`, `label` → `db.update_label`, redirect to `/`). Templates dir relative (`"templates"`) — **must run uvicorn from `admin/`**.
- **admin/templates/index.html** — Jinja2 template, loops `messages` tuples (`m[0]`=id, `m[1]`=chat_id, `m[2]`=text, `m[3]`=label), form posts label selection (frontend/backend/design) to `/label`.

## Entry Points
- **Bot/CLI**: `python main.py` (root) — starts Telethon client, runs until disconnected.
- **Admin server**: `cd admin && uvicorn app:app --reload` → http://127.0.0.1:8000
- **ML training**: `python ml/train.py` (run from `ml/` due to relative DB path `"../messages.db"`)

## Configuration
- No env files / config files / requirements.txt / pyproject.toml.
- Secrets/config hardcoded in `main.py`: `api_id`, `api_hash`, `ALLOWED_CHATS` (set of chat IDs), `SESSION_NAME`, `ML_CONFIDENCE_THRESHOLD`.
- Deps (manual install, from readme.md): `telethon fastapi uvicorn jinja2 scikit-learn joblib`.

## Tests
- **None exist** in repo. No test directory, no test framework config.

## Known Gotchas (from CLAUDE.md / verified in code)
- Two divergent `messages.db` files: root (used by `main.py`/`db.py`) vs `admin/messages.db` (stale copy, only used if admin run oddly) — admin/app.py actually imports root `db.py`, so it uses root DB when run correctly from `admin/`.
- Path inconsistency: `db.py` uses absolute `BASE_DIR`; `ml/train.py`/`ml/predict.py` use CWD-relative paths — breaks if run from wrong directory.
- `main.py` has placeholder Telegram credentials (`api_id=0`, `api_hash=""`) — non-functional until set.
