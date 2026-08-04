"""Round-trip проверка ML: обучение и предсказание используют один и тот же
абсолютный путь к model.pkl, даже если процесс запущен из чужого CWD."""

from ml import train, predict


TEXTS = [
    "нужен сайт на react",
    "верстка лендинга html css",
    "фронтенд на vue",
    "javascript и css",
    "html верстка страницы",
    "react компонент",
    "нужен api на fastapi",
    "backend на django",
    "серверная логика node",
    "flask api backend",
    "бэкенд и база данных",
    "api endpoint сервер",
]
LABELS = (
    ["frontend"] * 6
    + ["backend"] * 6
)


def test_train_and_predict_paths_match():
    # Оба модуля должны указывать на один и тот же файл модели.
    assert train.MODEL_PATH == predict.MODEL_PATH


def test_train_predict_from_foreign_cwd(tmp_path, monkeypatch):
    # Запускаемся из директории, отличной от корня репозитория.
    work_dir = tmp_path / "elsewhere"
    work_dir.mkdir()
    monkeypatch.chdir(work_dir)

    # Направляем модель во временный файл, чтобы не затирать боевую model.pkl,
    # но одним и тем же путём для train и predict.
    model_file = tmp_path / "model.pkl"
    monkeypatch.setattr(train, "MODEL_PATH", model_file)
    monkeypatch.setattr(predict, "MODEL_PATH", model_file)
    monkeypatch.setattr(predict, "_model", None)

    # Подменяем загрузку данных на синтетический датасет.
    monkeypatch.setattr(train, "load_data", lambda: (TEXTS, LABELS))

    train.train()
    assert model_file.exists(), "модель не сохранена по ожидаемому пути"

    label, confidence = predict.predict("нужен сайт на react верстка")
    assert label in {"frontend", "backend"}
    assert 0.0 <= confidence <= 1.0
