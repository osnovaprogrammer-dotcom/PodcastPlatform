import os
from pathlib import Path

settings = Path(__file__).with_name(".env")
if settings.exists():
    for line in settings.read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())

