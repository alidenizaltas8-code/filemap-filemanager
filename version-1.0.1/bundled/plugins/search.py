"""Arama eklentisi - gecerli dizin altinda isimle oge arar."""

from __future__ import annotations

import os
from pathlib import Path

PLUGIN = {
    "id": "search",
    "name": "Dosya Ara",
    "version": "1.0.0",
}

_LIMIT = 200


def _open_result(ctx, path: Path) -> None:
    if path.is_dir():
        ctx.fm.enter(_entry_for(path))
    else:
        ctx.fm.open_file(_entry_for(path))


def _entry_for(path: Path):
    from fm import Entry
    return Entry.from_path(path)


def _run_search(ctx) -> None:
    def do_search(pattern: str) -> None:
        pattern = pattern.strip()
        if not pattern:
            return
        base = ctx.fm.current_path
        results: list[Path] = []
        try:
            for root, dirs, files in os.walk(base):
                for name in dirs + files:
                    if pattern.lower() in name.lower():
                        results.append(Path(root) / name)
                        if len(results) >= _LIMIT:
                            break
                if len(results) >= _LIMIT:
                    break
        except OSError as exc:
            ctx.error(str(exc))
            return
        if not results:
            ctx.status(f"Bulunamadi: {pattern}")
            return
        labels: dict[str, Path] = {}
        options: list[str] = []
        for path in results:
            try:
                label = str(path.relative_to(base))
            except ValueError:
                label = str(path)
            labels[label] = path
            options.append(label)
        ctx.ui._prompt_list(
            f"Arama: {pattern} ({len(results)})",
            options,
            0,
            lambda choice: _open_result(ctx, labels[choice]) if choice in labels else None,
        )

    ctx.prompt("Aranacak isim:", do_search)


def register(api) -> None:
    api.register_action("search.find", "Dosya Ara", _run_search, default_keys=["/"])
    api.register_menu("Dosya ara (isimle)", _run_search)
