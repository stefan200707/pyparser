import joblib

MODEL_PATH = "ml/model.pkl"

_model = None

def load_model():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    return _model


def predict(text: str) -> tuple[str, float]:
    model = load_model()

    proba = model.predict_proba([text])[0]
    classes = model.classes_

    best_idx = proba.argmax()
    return classes[best_idx], proba[best_idx]
