"""Yapilandirma - temalar, son dizin, ayarlar."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from themes import DEFAULT_THEME


@dataclass
class Config:
    theme: str = DEFAULT_THEME
    last_path: str = ""
    show_hidden: bool = False
    confirm_delete: bool = True
    key_bindings: dict[str, list[str]] = field(default_factory=dict)
    plugins: dict[str, bool] = field(default_factory=dict)
    plugin_settings: dict[str, dict] = field(default_factory=dict)
    custom: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class ConfigManager:
    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or Path.home() / ".config" / "filemap"
        self.config_file = self.config_dir / "config.json"
        self.config = Config()
        self.load()

    def load(self) -> None:
        if not self.config_file.exists():
            return
        try:
            data = json.loads(self.config_file.read_text(encoding="utf-8"))
            self.config = Config.from_dict(data)
        except (json.JSONDecodeError, OSError):
            self.config = Config()

    def save(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(
            json.dumps(self.config.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def set_theme(self, name: str) -> None:
        self.config.theme = name
        self.save()

    def set_last_path(self, path: str) -> None:
        self.config.last_path = path
        self.save()
