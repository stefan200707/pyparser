import sqlite3
from pathlib import Path

import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

# Пути резолвятся от корня репозитория, независимо от текущей рабочей директории.
BASE_DIR = Path(__file__).resolve().parent.parent
DB_NAME = str(BASE_DIR / "messages.db")
MODEL_PATH = BASE_DIR / "ml" / "model.pkl"

def load_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT text, label
        FROM messages
        WHERE processed = 1 AND label IS NOT NULL
    """)

    rows = cursor.fetchall()
    conn.close()

    texts = [r[0] for r in rows]
    labels = [r[1] for r in rows]

    return texts, labels


def train():
    texts, labels = load_data()

    if len(texts) < 10:
        print("❌ Слишком мало данных для обучения")
        return

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            lowercase=True
        )),
        ("clf", LogisticRegression(
            max_iter=1000,
            n_jobs=-1
        ))
    ])

    pipeline.fit(texts, labels)

    joblib.dump(pipeline, MODEL_PATH)
    print("✅ Модель обучена и сохранена")


if __name__ == "__main__":
    train()
