# CLAUDE.md

Проект: Parser (GitHub: stefan200707/pyparser).

# Обзор репозитория для CLAUDE.md

## Назначение проекта
Telegram Order Parser Bot — система сбора, хранения и классификации сообщений из Telegram-чатов. Пайплайн: Telegram → Parser → Database → Classifier → Admin Panel → ML Model. Бот-юзербот (Telethon) слушает сообщения в заданных чатах, сохраняет их в SQLite, классифицирует по темам (frontend / backend / design) через rule-based правила с fallback на ML-модель (TF-IDF + LogisticRegression), а веб-админка на FastAPI позволяет просматривать и вручную размечать сообщения для дальнейшего дообучения модели.

## Стек
- **Язык:** Python
- **Telegram-клиент:** Telethon (userbot, `TelegramClient` + `events.NewMessage`)
- **Веб-фреймворк админки:** FastAPI + Jinja2 (шаблон `admin/templates/index.html`), запуск через Uvicorn
- **База данных:** SQLite (`sqlite3`, файл `messages.db`)
- **ML:** scikit-learn (`TfidfVectorizer`, `LogisticRegression`, `Pipeline`), сериализация модели через `joblib` (`ml/model.pkl`)
- Зависимости не зафиксированы в файле (нет `requirements.txt`/`pyproject.toml`), устанавливаются вручную (см. readme.md): `telethon fastapi uvicorn jinja2 scikit-learn joblib`

## Структура каталогов
```
.
├── main.py               # Telegram userbot: приём сообщений, сохранение, классификация (rules → ML)
├── db.py                 # Слой работы с SQLite (init_db, save_message, mark_processed, get_messages, update_label)
├── classifier.py         # Rule-based классификатор по regex (frontend/backend/design)
├── messages.db           # SQLite база данных сообщений
├── session.session       # Файл сессии Telethon
├── ml/
│   ├── train.py           # Обучение пайплайна TF-IDF + LogisticRegression, сохранение в model.pkl
│   ├── predict.py         # Загрузка модели и предсказание метки с вероятностью
│   └── model.pkl          # Обученная ML-модель
├── admin/
│   ├── app.py              # FastAPI-приложение: список сообщений, форма ручной разметки (/label)
│   ├── messages.db         # "Осиротевший" файл без таблицы messages — реально НЕ используется (см. аудит)
│   └── templates/
│       └── index.html      # HTML-шаблон админ-панели
├── requirements.txt       # Зафиксированные зависимости (+ pytest как dev)
├── tests/                 # pytest-тесты (CRUD db.py, закрытие соединения при исключении, round-trip ML)
│   ├── conftest.py         # Делает корень репозитория импортируемым независимо от CWD
│   ├── test_db.py
│   └── test_ml_roundtrip.py
├── .workflow-ai/
│   └── verify.sh          # Ставит зависимости (uv или python3 -m venv) и гоняет pytest -q
├── docs/
│   ├── audit/
│   │   └── full-project-audit.md   # Отчёт аудита всего проекта (безопасность/корректность/качество/тесты)
│   └── module-map.md       # Карта модулей: назначение каждого модуля, точки входа, связи через импорты
└── readme.md              # Основная документация проекта (на русском)
```
Каталоги `__pycache__` и `ml/__pycache__`, `admin/__pycache__` — скомпилированные `.pyc`, в репозиторий попали случайно (кэш Python).

## Команды сборки/тестов/линтера
Линтеров и CI-конфигураций в репозитории **нет**. Есть тесты (pytest, каталог `tests/`) и
скрипт проверки `./.workflow-ai/verify.sh` (ставит зависимости через `uv`/`python3 -m venv`
и запускает `pytest -q`). Зависимости зафиксированы в `requirements.txt`.

- Создание окружения:
  ```bash
  python -m venv .venv
  source .venv/bin/activate
  ```
- Установка зависимостей:
  ```bash
  pip install -r requirements.txt
  ```
- Запуск тестов:
  ```bash
  pytest -q
  ```
- Полная проверка (окружение + зависимости + тесты):
  ```bash
  ./.workflow-ai/verify.sh
  ```
- Запуск бота:
  ```bash
  python main.py
  ```
- Запуск админки:
  ```bash
  cd admin
  uvicorn app:app --reload
  ```
- Обучение ML-модели (после накопления ≥10 размеченных сообщений — фактическая проверка в `ml/train.py`, в readme указано минимум 20):
  ```bash
  python ml/train.py
  ```
- Прямой доступ к БД: `sqlite3 messages.db`

Перед первым запуском бота нужно вручную вписать `api_id`/`api_hash` (Telegram API) в `main.py` — сейчас там заглушки (`api_id = 0`, `api_hash = ""`).

## Конвенции кода
- Код и комментарии — смесь английского (идентификаторы) и русского (комментарии, print-сообщения с эмодзи: 📏 RULE, 🤖 ML, ❔ NO LABEL).
- Простая процедурная структура без классов, без типизации через `mypy`/`pydantic`; используются point-free функции с прямыми SQL-запросами через `sqlite3`.
- Форматирование — обычный PEP 8-подобный стиль, но нет конфигурации `black`/`flake8`/`ruff`.
- Подключения к SQLite идут через контекст-менеджер `db.get_connection()` (гарантирует
  закрытие соединения даже при исключении; включает `PRAGMA journal_mode=WAL` и
  `busy_timeout`). ВСЕ функции `db.py` используют его.
- В async-хендлере Telethon (`main.py`) синхронные вызовы `db.*` обёрнуты в
  `asyncio.to_thread`, чтобы не блокировать event loop.
- Пути к БД/модели/шаблонам резолвятся от корня репозитория через `pathlib`/`BASE_DIR`
  независимо от CWD: `db.py` (`BASE_DIR`), `ml/train.py` и `ml/predict.py` указывают на один
  и тот же `ml/model.pkl` (`Path(__file__)...`), `admin/app.py` резолвит `templates/` и
  корневой `db.py` от своего каталога. Прежней зависимости от CWD больше нет.
- Секретные данные (`api_id`, `api_hash`) хранятся прямо в исходном коде `main.py`, а не в переменных окружения/`.env`.
- Файл `admin/messages.db` — проверено, что реального использования нет (у него нет таблицы `messages`); `admin/app.py` через `sys.path.append("..")` импортирует корневой `db.py`, который резолвит путь к БД через `BASE_DIR = os.path.dirname(os.path.abspath(__file__))`, то есть всегда указывает на корневой `messages.db` независимо от CWD.

## Аудит проекта
Полный аудит проекта (корректность, безопасность, производительность, качество кода,
покрытие тестами) — см. `docs/audit/full-project-audit.md`. Код при аудите не менялся.
Критичные находки, которые стоит закрыть в первую очередь при следующих доработках:
- `session.session`, `messages.db`, `admin/messages.db` лежат в рабочем дереве репозитория
  без `.gitignore` — файл сессии Telethon и БД с персональными данными пользователей рискуют
  попасть в git-историю (или уже там, если репозиторий уже коммитился/пушился).
- В `admin/app.py` нет аутентификации — `GET /` и `POST /label` открыты для любого, у кого
  есть сетевой доступ к `uvicorn`.
- ~~`ml/train.py` (путь `DB_NAME = "../messages.db"`) ломается при `python ml/train.py`
  из корня~~ — **исправлено**: пути в `ml/train.py`/`ml/predict.py` теперь резолвятся от корня
  репозитория через `pathlib`, скрипт работает из любой директории.

## Карта модулей
Полная карта модулей (назначение каждого модуля/папки одной строкой, точки входа бота/админки/
обучения модели, кто кого импортирует) — см. `docs/module-map.md`. Составлена по подходу
`.claude/skills/codebase-design/SKILL.md` (глубина модуля как отношение маленького интерфейса
к спрятанной за ним сложности). Код при составлении карты не менялся.

---

При каждом изменении проекта — изменять и дополнять CLAUDE.md.
