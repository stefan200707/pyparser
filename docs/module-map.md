# Карта модулей

Карта модулей репозитория Telegram Order Parser Bot: назначение каждого модуля,
точки входа и связи через импорты. Код не менялся — это чисто описательный документ
(см. подход к модулям как к "интерфейс + реализация" в `.claude/skills/codebase-design/SKILL.md`).

## Модули верхнего уровня

| Модуль | Назначение (одна строка) |
|---|---|
| `main.py` | Telegram-юзербот (Telethon): слушает сообщения в разрешённых чатах, сохраняет их в БД и классифицирует (правила → ML). |
| `db.py` | Слой доступа к SQLite: инициализация схемы, сохранение сообщений, разметка, выборка и обновление меток. |
| `classifier.py` | Rule-based классификатор: сопоставляет текст с regex-правилами и возвращает список подходящих меток (`frontend`/`backend`/`design`). |
| `ml/` | Пакет ML-классификации: обучение (`train.py`) и инференс (`predict.py`) пайплайна TF-IDF + LogisticRegression, сериализуемого в `model.pkl`. |
| `admin/` | Веб-админка на FastAPI + Jinja2: просмотр сохранённых сообщений и ручная разметка меток через форму. |

Внутри `ml/`:
- `ml/train.py` — обучает `Pipeline(TfidfVectorizer → LogisticRegression)` на размеченных сообщениях из БД (`processed=1 AND label IS NOT NULL`, минимум 10 примеров) и сохраняет модель в `model.pkl`.
- `ml/predict.py` — лениво загружает `model.pkl` и выдаёт `(label, confidence)` для произвольного текста.

Внутри `admin/`:
- `admin/app.py` — FastAPI-приложение с двумя маршрутами (`GET /`, `POST /label`).
- `admin/templates/index.html` — Jinja2-шаблон: таблица сообщений + форма ручной разметки (`POST /label` с полями `message_id`, `label`).

## Точки входа

- **Бот**: `python main.py` — запускает `asyncio.run(main())`, который вызывает `init_db()`,
  затем `client.start()` и `client.run_until_disconnected()` (Telethon-клиент, слушающий
  `events.NewMessage`). До запуска нужно вписать реальные `api_id`/`api_hash` в `main.py`
  (сейчас там заглушки).
- **Админка**: `cd admin && uvicorn app:app --reload` — поднимает FastAPI-приложение `app`
  из `admin/app.py`; шаблоны резолвятся относительно CWD (`Jinja2Templates(directory="templates")`),
  поэтому команду нужно выполнять именно из каталога `admin/`.
- **Обучение модели**: `python ml/train.py`, но фактически рабочий вариант — `cd ml && python train.py`,
  так как `DB_NAME = "../messages.db"` резолвится относительно текущей рабочей директории
  (см. `docs/audit/full-project-audit.md`).

## Связи между модулями (кто кого импортирует)

```
main.py
 ├── from db import init_db, save_message, mark_processed
 ├── from classifier import classify
 ├── from ml.predict import predict      (в try/except; ML_AVAILABLE=False при ошибке импорта)
 └── from telethon import TelegramClient, events

admin/app.py
 ├── import sys; sys.path.append("..")   (добавляет корень репозитория в sys.path)
 ├── from db import get_messages, update_label   (импортирует корневой db.py, а не admin/messages.db)
 └── from fastapi import ...; Jinja2Templates(directory="templates")

ml/train.py
 ├── использует sqlite3 напрямую с DB_NAME = "../messages.db" (НЕ импортирует db.py)
 └── from sklearn... ; import joblib

ml/predict.py
 └── import joblib   (загружает MODEL_PATH = "ml/model.pkl", не импортирует ml/train.py)

classifier.py, db.py
 └── не импортируют другие модули проекта (используют только stdlib: re / sqlite3, os)
```

Ключевые наблюдения о связях:

- `db.py` — единственный модуль, работающий с SQLite напрямую через параметризованные функции;
  и `main.py`, и `admin/app.py` используют именно его (а не собственные SQL-запросы), поэтому
  оба всегда пишут/читают один и тот же файл `messages.db` в корне репозитория (`db.py` вычисляет
  путь абсолютно через `BASE_DIR`, независимо от того, откуда запущен процесс).
- `ml/train.py` и `ml/predict.py` **не импортируют** `db.py` и друг друга — это самостоятельные
  скрипты с собственной (относительной, CWD-зависимой) логикой доступа к БД/модели, что и создаёт
  известную хрупкость путей, описанную в `docs/audit/full-project-audit.md`.
- `main.py` зависит от `ml.predict` только как от fallback-классификатора (после `classifier.classify`);
  при отсутствии обученной модели (`ml/model.pkl`) ML-ветка отключается через `ML_AVAILABLE`.
- `classifier.py` не имеет внешних зависимостей внутри проекта — чистая функция `classify(text) -> list[str]`,
  что делает её глубоким модулем в терминологии `codebase-design`: маленький интерфейс (одна функция),
  вся сложность regex-правил спрятана внутри.
