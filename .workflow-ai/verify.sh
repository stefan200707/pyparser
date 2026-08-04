#!/usr/bin/env bash
# Устанавливает зависимости проекта и прогоняет тесты.
# Ненулевой код выхода, если тесты красные.
set -euo pipefail

# Корень репозитория (родитель каталога .workflow-ai).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_DIR=".venv"

if command -v uv >/dev/null 2>&1; then
    echo "==> Использую uv для окружения"
    uv venv "$VENV_DIR"
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    uv pip install -r requirements.txt
else
    echo "==> Использую python3 -m venv для окружения"
    python3 -m venv "$VENV_DIR"
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
fi

echo "==> Запуск тестов"
pytest -q
