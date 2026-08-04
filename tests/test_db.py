import sqlite3

import pytest

import db


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Направляем db-слой на временную БД и инициализируем схему."""
    db_path = tmp_path / "test_messages.db"
    monkeypatch.setattr(db, "DB_NAME", str(db_path))
    db.init_db()
    return db_path


def _sample(message_id=1, chat_id=100, text="нужен сайт на react"):
    return {
        "chat_id": chat_id,
        "message_id": message_id,
        "user_id": 42,
        "username": "tester",
        "text": text,
        "date": "2024-01-01T00:00:00",
    }


def test_crud_round_trip(temp_db):
    # create
    db.save_message(_sample(message_id=1, text="hello world"))
    rows = db.get_messages()
    assert len(rows) == 1
    row = rows[0]
    # (id, chat_id, text, label, processed, date)
    assert row[2] == "hello world"
    assert row[3] is None
    assert row[4] == 0

    # update via mark_processed
    db.mark_processed(chat_id=100, message_id=1, label="frontend")
    rows = db.get_messages(label="frontend")
    assert len(rows) == 1
    assert rows[0][3] == "frontend"
    assert rows[0][4] == 1

    # update_label by row id
    row_id = rows[0][0]
    db.update_label(row_id, "backend")
    rows = db.get_messages(label="backend")
    assert len(rows) == 1
    assert rows[0][0] == row_id
    assert rows[0][3] == "backend"


def test_save_message_is_idempotent(temp_db):
    db.save_message(_sample(message_id=7))
    db.save_message(_sample(message_id=7))  # дубликат — должен быть проигнорирован
    rows = db.get_messages()
    assert len(rows) == 1


def test_get_messages_limit(temp_db):
    for i in range(5):
        db.save_message(_sample(message_id=i))
    rows = db.get_messages(limit=2)
    assert len(rows) == 2


class _TrackingConnection:
    """Обёртка вокруг реального соединения, у которой cursor() кидает исключение
    и которая учитывает факт закрытия."""

    def __init__(self, real):
        self._real = real
        self.closed = False

    def execute(self, *args, **kwargs):
        return self._real.execute(*args, **kwargs)

    def commit(self):
        return self._real.commit()

    def cursor(self):
        raise RuntimeError("boom during cursor()")

    def close(self):
        self.closed = True
        self._real.close()


def test_connection_closed_on_exception(temp_db, monkeypatch):
    created = []
    real_connect = sqlite3.connect

    def fake_connect(*args, **kwargs):
        conn = _TrackingConnection(real_connect(*args, **kwargs))
        created.append(conn)
        return conn

    monkeypatch.setattr(db.sqlite3, "connect", fake_connect)

    with pytest.raises(RuntimeError):
        db.update_label(1, "frontend")

    assert created, "get_connection не открыл соединение"
    assert created[-1].closed, "соединение не было закрыто при исключении"
