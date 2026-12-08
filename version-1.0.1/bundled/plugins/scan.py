"""Disk tarayici eklentisi - kendi alt menusunu tanimlar."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

PLUGIN = {
    "id": "scan",
    "name": "Disk Tarayici",
    "version": "1.0.0",
}

_TOP_N = 10


def _fmt(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


def _walk_size(path: Path) -> int:
    total = 0
    if path.is_file():
        try:
            return path.lstat().st_size
        except OSError:
            return 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).lstat().st_size
            except OSError:
                pass
    return total


def _size_selected(ctx) -> None:
    entry = ctx.entry
    if entry is None or entry.name == "..":
        ctx.error("Boyut icin gecerli bir oge secin")
        return
    size = _walk_size(entry.path)
    ctx.status(f"Boyut: {entry.name} = {_fmt(size)}")


def _biggest(ctx) -> None:
    base = ctx.fm.current_path
    found: list[tuple[int, Path]] = []
    try:
        for root, _dirs, files in os.walk(base):
            for name in files:
                full = Path(root) / name
                try:
                    found.append((full.lstat().st_size, full))
                except OSError:
                    pass
    except OSError as exc:
        ctx.error(str(exc))
        return
    if not found:
        ctx.status("Dosya bulunamadi")
        return
    found.sort(key=lambda item: item[0], reverse=True)
    top = found[:_TOP_N]
    labels: dict[str, Path] = {}
    options: list[str] = []
    for size, path in top:
        try:
            label = f"{_fmt(size):>10}  {path.relative_to(base)}"
        except ValueError:
            label = f"{_fmt(size):>10}  {path}"
        labels[label] = path
        options.append(label)

    def on_select(selected: str) -> None:
        path = labels.get(selected)
        if path is not None:
            ctx.status(f"En buyuk: {path} ({_fmt(_walk_size(path))})")

    ctx.pick(f"En buyuk {len(top)} dosya", options, on_select)


def _disk(ctx) -> None:
    try:
        usage = shutil.disk_usage(str(ctx.fm.current_path))
    except OSError as exc:
        ctx.error(str(exc))
        return
    pct = (usage.used / usage.total * 100) if usage.total else 0
    ctx.status(
        f"Disk: toplam {_fmt(usage.total)} | dolu {_fmt(usage.used)} "
        f"({pct:.1f}%) | bos {_fmt(usage.free)}")


def _menu(ctx) -> list[tuple[str, callable]]:
    return [
        ("Klasor boyutu (secili)", _size_selected),
        ("En buyuk dosyalar", _biggest),
        ("Disk kullanimi", _disk),
    ]


def register(api) -> None:
    api.register_submenu("Disk tarayici", _menu)
