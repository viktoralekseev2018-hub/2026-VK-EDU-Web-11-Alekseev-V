"""Создать конфигурации или дополнить их без замены существующих значений."""
from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parent
defaults = dict(line.split("=", 1) for line in (root / ".env.example").read_text(
    encoding="utf-8").splitlines() if line and not line.startswith("#"))
for key, value in defaults.items():
    if not value:
        defaults[key] = token_urlsafe(48)

docker = dict(defaults, POSTGRES_HOST="db", REDIS_HOST="redis", EMAIL_HOST="maildev",
              CENTRIFUGO_API_URL="http://centrifugo:8000/api/publish")
for name, config in [(".env.local", defaults), (".env.docker", docker)]:
    path = root / name
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = {line.partition("=")[0].strip() for line in old.splitlines()}
    with path.open("a", encoding="utf-8") as file:
        if old and not old.endswith("\n"):
            file.write("\n")
        for key, value in config.items():
            if key not in existing:
                print(f"{key}={value}", file=file)
    print(f"Проверен {name}")
