"""Tema sistemi - dosya yoneticisi icin renk ve stil tanimlari."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict


@dataclass
class Theme:
    """Tek bir tema tanimi."""

    name: str
    background: int = 0
    foreground: int = 7
    header: int = 4
    selected: int = 2
    directory: int = 6
    executable: int = 2
    file: int = 7
    error: int = 1
    status: int = 5
    highlight: int = 3
    bold: bool = False
    attrs: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Theme":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


BUILTIN_THEMES: Dict[str, Theme] = {
    "dark": Theme(
        name="dark",
        background=0,
        foreground=7,
        header=4,
        selected=2,
        directory=6,
        executable=2,
        file=7,
        error=1,
        status=5,
        highlight=3,
    ),
    "light": Theme(
        name="light",
        background=7,
        foreground=0,
        header=4,
        selected=6,
        directory=2,
        executable=2,
        file=0,
        error=1,
        status=5,
        highlight=3,
    ),
    "matrix": Theme(
        name="matrix",
        background=0,
        foreground=2,
        header=2,
        selected=6,
        directory=6,
        executable=2,
        file=2,
        error=1,
        status=5,
        highlight=3,
    ),
    "retro": Theme(
        name="retro",
        background=0,
        foreground=6,
        header=3,
        selected=4,
        directory=6,
        executable=2,
        file=7,
        error=1,
        status=5,
        highlight=3,
    ),
}

DEFAULT_THEME = "dark"


class ThemeManager:
    """Temalari yonetir, yukler ve kaydeder."""

    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or Path.home() / ".config" / "filemap"
        self.themes: Dict[str, Theme] = dict(BUILTIN_THEMES)
        self.current_name: str = DEFAULT_THEME
        self._load_custom_themes()

    @property
    def current(self) -> Theme:
        return self.themes[self.current_name]

    def _load_custom_themes(self) -> None:
        themes_file = self.config_dir / "themes.json"
        if not themes_file.exists():
            return
        try:
            data = json.loads(themes_file.read_text(encoding="utf-8"))
            for name, raw in data.items():
                self.themes[name] = Theme.from_dict(raw)
        except (json.JSONDecodeError, OSError):
            pass

    def save_custom_themes(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        themes_file = self.config_dir / "themes.json"
        data = {name: theme.to_dict() for name, theme in self.themes.items()}
        themes_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def add_theme(self, theme: Theme, persist: bool = True) -> None:
        self.themes[theme.name] = theme
        if persist:
            self.save_custom_themes()

    def set_theme(self, name: str) -> bool:
        if name in self.themes:
            self.current_name = name
            return True
        return False

    def list_themes(self) -> list[str]:
        return sorted(self.themes.keys())
