"""Dosya bilgisi eklentisi - tur, boyut, izinler, degisim zamani."""

from __future__ import annotations

import os
import stat
import time
from pathlib import Path

PLUGIN = {
    "id": "info",
    "name": "Dosya Bilgisi",
    "version": "1.0.0",
}


def _fmt_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for root, _dirs, files in os.walk(path):
            for name in files:
                try:
                    total += (Path(root) / name).lstat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


def show(ctx) -> None:
    entry = ctx.entry
    if entry is None or entry.name == "..":
        ctx.error("Bilgi icin gecerli bir oge secin")
        return
    size = _dir_size(entry.path) if entry.is_dir else entry.size
    mtime = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(entry.mtime))
    try:
        mode = stat.filemode(entry.path.lstat().st_mode)
    except OSError:
        mode = "-"
    kind = "Dizin" if entry.is_dir else "Dosya"
    ctx.status(f"{kind}: {entry.name} | {_fmt_size(size)} | {mtime} | {mode} | {entry.path}")


def register(api) -> None:
    api.register_action("info.show", "Dosya Bilgisi", show, default_keys=["i"])
    api.register_menu("Dosya bilgisi (secili)", show)
