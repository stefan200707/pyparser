# Telegram Order Parser Bot

Система для сбора, хранения и классификации сообщений из Telegram-чатов с возможностью ручной разметки и последующего машинного обучения.

Telegram → Parser → Database → Classifier → Admin Panel → ML Model

---

## 🚀 Возможности

- Подключение к Telegram как userbot (Telethon)
- Сохранение всех сообщений в SQLite
- Rule‑based классификация (frontend / backend / design)
- ML‑классификация (TF‑IDF + LogisticRegression)
- Гибридный режим: rules → ML
- Веб‑админка для просмотра и правки сообщений
- Подготовка датасета для обучения

---

## 📂 Структура проекта

```
thchat/
├── main.py            # Telegram parser
├── db.py              # Работа с БД
├── classifier.py      # Rule-based классификатор
├── messages.db        # SQLite база данных
├── ml/
│   ├── train.py       # Обучение ML
│   ├── predict.py     # Предсказание
│   └── model.pkl      # Сохранённая модель
├── admin/
│   ├── app.py         # FastAPI сервер
│   └── templates/
│       └── index.html # HTML админки
└── .venv/
```

---

## ⚙️ Установка

Создать виртуальное окружение:

```bash
python -m venv .venv
source .venv/bin/activate
```

Установить зависимости (зафиксированы в `requirements.txt`):

```bash
pip install -r requirements.txt
```

---

## ✅ Тесты

Тесты (pytest) лежат в каталоге `tests/`. Запуск:

```bash
pytest -q
```

Полную проверку (создание окружения, установка зависимостей и прогон тестов)
можно выполнить одной командой:

```bash
./.workflow-ai/verify.sh
```

---

## 🔑 Настройка Telegram

1. Получить api_id и api_hash:
   https://my.telegram.org

2. В `main.py` вставить значения:

```python
api_id = 123456
api_hash = "API_HASH"
```

3. Указать нужные чаты:

```python
ALLOWED_CHATS = {
    -1001234567890,
}
```

---

## ▶ Запуск бота

```bash
python main.py
```

При первом запуске появится запрос кода из Telegram.

---

## ▶ Запуск админки

```bash
cd admin
uvicorn app:app --reload
```

Открыть в браузере:

```
http://127.0.0.1:8000
```

---

## 🧠 Логика работы

1. Бот получает сообщение
2. Сохраняет в БД
3. Пробует rule‑based классификацию
4. Если не найдено — пробует ML
5. Сохраняет label
6. Админка отображает результат

---

## 🤖 Обучение ML

После накопления минимум 20 размеченных сообщений:

```bash
python ml/train.py
```

Появится файл:

```
ml/model.pkl
```

После этого ML автоматически подключится.

---

## 🗄 Работа с БД вручную

Открыть SQLite:

```bash
sqlite3 messages.db
```

Показать таблицы:

```sql
.tables
```

Посмотреть сообщения:

```sql
SELECT id, text, label FROM messages;
```

---

## 🏗 Архитектура

- Асинхронный event‑driven backend
- Разделение слоёв:
  - ingestion (main.py)
  - storage (db.py)
  - rules (classifier.py)
  - ML (ml/)
  - admin (FastAPI)

---

## 📈 Идеи для развития

- Уведомления о новых заказах
- PostgreSQL вместо SQLite
- Docker
- LLM‑саммари заявок
- Поиск и фильтры



