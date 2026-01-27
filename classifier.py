import re

RULES = {
    "frontend": re.compile(
        r"\b(сайт|лендинг|верстк|html|css|js|javascript|react|vue|frontend|фронт)\b",
        re.IGNORECASE
    ),
    "backend": re.compile(
        r"\b(api|backend|бэкенд|сервер|django|flask|node|fastapi)\b",
        re.IGNORECASE
    ),
    "design": re.compile(
        r"\b(дизайн|ui|ux|figma|макет|прототип)\b",
        re.IGNORECASE
    ),
}

def classify(text: str) -> list[str]:
    if not text:
        return []

    labels = []
    for label, pattern in RULES.items():
        if pattern.search(text):
            labels.append(label)

    return labels
