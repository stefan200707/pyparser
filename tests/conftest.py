import os
import sys

# Делаем корень репозитория импортируемым (db, ml.* ...) независимо от того,
# из какой директории запущен pytest.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
