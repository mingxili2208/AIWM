from __future__ import annotations

import json
import os
from pathlib import Path

from platformdirs import user_config_path

APP_NAME = "aiwm"
WORKSPACE_DIR = ".phd-workspace"
DATABASE_NAME = "workspace.db"
MAX_CONTENT_BYTES = 10 * 1024 * 1024

DEFAULT_IGNORES = [
    "node_modules/",
    "__pycache__/",
    ".venv/",
    "venv/",
    "build/",
    "dist/",
    ".cache/",
    "*.pyc",
    "*.aux",
    "*.log",
    "*.out",
    "*.toc",
    "*.synctex.gz",
    "*.tmp",
]

HARD_IGNORES = [".git/", WORKSPACE_DIR + "/"]


def config_dir() -> Path:
    override = os.getenv("AIWM_CONFIG_DIR")
    return Path(override).expanduser().resolve() if override else user_config_path(APP_NAME)


def registry_path() -> Path:
    return config_dir() / "registry.json"


def set_current_workspace(root_path: Path) -> None:
    target = registry_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps({"current_workspace": str(root_path)}, indent=2),
        encoding="utf-8",
    )


def get_current_workspace_root() -> Path | None:
    target = registry_path()
    if not target.exists():
        return None
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
        root = Path(payload["current_workspace"]).expanduser().resolve()
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None
    return root if (root / WORKSPACE_DIR / DATABASE_NAME).is_file() else None


def workspace_db_path(root_path: Path) -> Path:
    return root_path / WORKSPACE_DIR / DATABASE_NAME

