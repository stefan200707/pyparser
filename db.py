import sqlite3

import os
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "messages.db")


@contextmanager
def get_connection():
    """Единый helper подключения к SQLite.

    Гарантированно закрывает соединение (даже при исключении внутри блока),
    включает WAL-журнал и busy_timeout для устойчивости к блокировкам.
    """
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        yield conn
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL,
            user_id INTEGER,
            username TEXT,
            text TEXT,
            date TEXT,
            processed INTEGER DEFAULT 0,
            label TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(chat_id, message_id)
        )
        """)

        conn.commit()


def save_message(data: dict):
    with get_connection() as conn:
        cursor = conn.cursor()

        try:
            cursor.execute("""
            INSERT INTO messages (
                chat_id, message_id, user_id, username, text, date
            ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                data["chat_id"],
                data["message_id"],
                data["user_id"],
                data["username"],
                data["text"],
                data["date"],
            ))
            conn.commit()
        except sqlite3.IntegrityError:
            # сообщение уже есть — пропускаем
            pass


def mark_processed(chat_id, message_id, label):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
        UPDATE messages
        SET processed = 1,
            label = ?
        WHERE chat_id = ? AND message_id = ?
        """, (label, chat_id, message_id))

        conn.commit()


def get_messages(limit=100, label=None):
    with get_connection() as conn:
        cursor = conn.cursor()

        if label:
            cursor.execute("""
                SELECT id, chat_id, text, label, processed, date
                FROM messages
                WHERE label = ?
                ORDER BY id DESC
                LIMIT ?
            """, (label, limit))
        else:
            cursor.execute("""
                SELECT id, chat_id, text, label, processed, date
                FROM messages
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

        return cursor.fetchall()


def update_label(message_id, label):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE messages
            SET label = ?, processed = 1
            WHERE id = ?
        """, (label, message_id))

        conn.commit()
